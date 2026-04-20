import logging
from typing import Dict, Any, List
from google import genai
from google.genai import types
from ..config import settings
from ..models.schemas import ExecutionResult, ChartPoint, FormField
from ..tools.code_executor import execute_simulation
from ..tools.gemini_retry import gemini_call_with_retry

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You write Python simulations to model ANY life decision using ONLY numeric variables.

GOLDEN RULE: Use ONLY the variable names given in the prompt. NEVER access string/select variables in if-statements or comparisons. NEVER invent new variable names.

All select/categorical variables are already encoded as numbers (0, 1, 2...) or you can simply IGNORE them in your math and work only with the numeric ones.

RULES:
1. Use ONLY: numpy as np, math (already imported)
2. MUST define: result = {"p10":{...}, "base":{...}, "p90":{...}, "summary":"...", "chart_data":[...]}
3. chart_data: exactly 10 dicts with keys: year(int), p10(float), base(float), p90(float), label(str)
4. Under 35 lines. No imports. No print. No file I/O.
5. NEVER write: if variable == "some string" — ALL variables are numeric
6. NEVER invent variable names — only use the ones given

TEMPLATE (adapt for any decision):
np.random.seed(42)
# Use only numeric inputs given — ignore or skip string ones
base_value = monthly_income * 12   # or whatever key metric fits
p10_mult, base_mult, p90_mult = 0.6, 1.0, 1.5   # pessimistic / base / optimistic
chart_data = [{"year": i, "p10": base_value*p10_mult*i*0.9, "base": base_value*base_mult*i, "p90": base_value*p90_mult*i*1.1, "label": f"Year {i}"} for i in range(1,11)]
result = {
    "p10": {"outcome_pessimistic": chart_data[-1]["p10"]},
    "base": {"outcome_base": chart_data[-1]["base"]},
    "p90": {"outcome_optimistic": chart_data[-1]["p90"]},
    "summary": "Summary sentence with specific numbers.",
    "chart_data": chart_data
}"""


def _check_syntax(code: str) -> str:
    import ast
    try:
        ast.parse(code)
        return ""
    except SyntaxError as e:
        return f"line {e.lineno}: {e.msg}"


def _check_undefined_vars(code: str, defined_vars: list[str]) -> str:
    """Check if code references variables not in defined_vars (basic heuristic)."""
    import ast, builtins
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return ""
    assigned = set(defined_vars) | set(dir(builtins)) | {"np", "math", "result", "i", "j", "k", "range", "len", "int", "float", "str", "list", "dict", "True", "False", "None"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    assigned.add(t.id)
        elif isinstance(node, ast.For):
            if isinstance(node.target, ast.Name):
                assigned.add(node.target.id)
    errors = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in assigned:
                errors.append(node.id)
    return f"Undefined variables: {', '.join(set(errors))}" if errors else ""


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
        text = "\n".join(lines[1:end])
    return text.strip()


async def run_coder_agent(
    query: str,
    domain: str,
    fields: List[FormField],
    user_inputs: Dict[str, Any],
    web_context: str,
    send,
) -> ExecutionResult:
    await send("step", {"step": "coding", "message": "Writing simulation..."})

    client = genai.Client(api_key=settings.gemini_api_key)

    # Convert select fields to numeric index so coder never sees string values
    numeric_inputs: Dict[str, Any] = {}
    for f in fields:
        val = user_inputs.get(f.id, 0)
        if f.type == "select" and f.options and isinstance(val, str):
            try:
                numeric_inputs[f.id] = f.options.index(val)
            except ValueError:
                numeric_inputs[f.id] = 0
        else:
            try:
                numeric_inputs[f.id] = float(val) if val != "" else 0
            except (TypeError, ValueError):
                numeric_inputs[f.id] = 0

    defined_var_names = [f.id for f in fields]
    inputs_lines = "\n".join(
        f"{f.id} = {numeric_inputs[f.id]}  # {f.label}"
        + (f" | options: {f.options}" if f.type == "select" and f.options else "")
        for f in fields
    )

    prompt = f"""Decision: {query}
Domain: {domain}

# ALL variables are numeric. Use ONLY these exact names:
{inputs_lines}

Model the 10-year outcome. p10=pessimistic, base=most likely, p90=optimistic.
NEVER compare variables to strings. NEVER use variable names not listed above.
Define `result` at the end."""

    code = await _generate_code(client, prompt)
    await send("code_written", {"code": code})
    await send("step", {"step": "executing", "message": "Running simulation..."})

    var_list_str = ", ".join(defined_var_names)

    for attempt in range(4):
        syntax_err = _check_syntax(code)
        if syntax_err:
            if attempt == 3:
                raise RuntimeError(f"Syntax error after 4 attempts: {syntax_err}")
            logger.warning(f"Syntax error (attempt {attempt+1}): {syntax_err}")
            await send("step", {"step": "retrying", "message": f"Fixing syntax... (attempt {attempt+2})"})
            prompt = f"{prompt}\n\nSYNTAX ERROR: {syntax_err}\nOnly allowed variable names: {var_list_str}\nRewrite the ENTIRE script cleanly."
            code = await _generate_code(client, prompt)
            await send("code_written", {"code": code})
            continue

        undef_err = _check_undefined_vars(code, defined_var_names)
        if undef_err:
            if attempt == 3:
                raise RuntimeError(f"Undefined variables after 4 attempts: {undef_err}")
            logger.warning(f"Undefined vars (attempt {attempt+1}): {undef_err}")
            await send("step", {"step": "retrying", "message": f"Fixing variables... (attempt {attempt+2})"})
            prompt = f"{prompt}\n\nUNDEFINED VARIABLES ERROR: {undef_err}\nOnly allowed variable names: {var_list_str}\nDo NOT use any other name. Rewrite completely."
            code = await _generate_code(client, prompt)
            await send("code_written", {"code": code})
            continue

        try:
            executable_code = f"{inputs_lines}\n\n{code}"
            raw = execute_simulation(executable_code)
            break
        except RuntimeError as e:
            if attempt == 3:
                raise
            err_msg = str(e)
            logger.warning(f"Execution failed (attempt {attempt+1}): {err_msg}")
            await send("step", {"step": "retrying", "message": f"Fixing code... (attempt {attempt+2})"})
            prompt = f"{prompt}\n\nRUNTIME ERROR: {err_msg[:400]}\nOnly allowed variable names: {var_list_str}\nRewrite completely."
            code = await _generate_code(client, prompt)
            await send("code_written", {"code": code})

    chart_data = [ChartPoint(**p) for p in raw.get("chart_data", [])]
    result = ExecutionResult(
        p10=raw.get("p10", {}),
        p90=raw.get("p90", {}),
        base=raw.get("base", {}),
        summary=raw.get("summary", "Simulation complete."),
        chart_data=chart_data,
    )

    await send("simulation_result", {
        "p10": result.p10,
        "p90": result.p90,
        "base": result.base,
        "summary": result.summary,
        "chart_data": [p.model_dump() for p in result.chart_data],
    })
    return result


async def _generate_code(client: genai.Client, prompt: str) -> str:
    response = await gemini_call_with_retry(
        client.aio.models.generate_content,
        model=settings.model_fast,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
            max_output_tokens=3000,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        ),
    )
    return _strip_fences(response.text)
