import ast
with open('esclavo333/flujos/cambio_ieps/controller.py', 'r', encoding='utf-8') as f:
    try:
        code = f.read()
        ast.parse(code)
        print("✓ Syntax is valid!")
    except SyntaxError as e:
        print(f"✗ Syntax Error at line {e.lineno}: {e.msg}")
        print(f"  Text: {e.text}")
        if e.offset:
            print(f"  >{(' ' * (e.offset - 1))}^")
