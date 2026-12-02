from app.ingestion.chunker import chunk_file


def test_python_function_and_class_boundaries():
    code = (
        "import os\n"
        "\n"
        "API_KEY = os.environ['KEY']\n"
        "\n"
        "def add(a, b):\n"
        "    return a + b\n"
        "\n"
        "class Foo:\n"
        "    def bar(self):\n"
        "        pass\n"
    )
    drafts = chunk_file("app/foo.py", code, max_chunk_chars=4000)

    by_symbol = {d.symbol_name: d for d in drafts}
    assert by_symbol["add"].kind == "function"
    assert by_symbol["add"].start_line == 5
    assert by_symbol["add"].end_line == 6
    assert by_symbol["Foo"].kind == "class"
    assert "def bar" in by_symbol["Foo"].code

    leading_block = next(d for d in drafts if d.symbol_name is None)
    assert leading_block.kind == "text_block"
    assert "API_KEY" in leading_block.code


def test_javascript_function_and_class():
    code = (
        "function add(a, b) { return a + b; }\n"
        "\n"
        "class Foo {\n"
        "  bar() { return 1; }\n"
        "}\n"
    )
    drafts = chunk_file("src/foo.js", code, max_chunk_chars=4000)
    by_symbol = {d.symbol_name: d for d in drafts}
    assert by_symbol["add"].kind == "function"
    assert by_symbol["Foo"].kind == "class"


def test_unsupported_extension_falls_back_to_text_blocks():
    code = "\n".join(f"line {i}" for i in range(5))
    drafts = chunk_file("README.md", code, max_chunk_chars=4000)
    assert len(drafts) == 1
    assert drafts[0].kind == "text_block"
    assert drafts[0].language == "md"


def test_oversized_chunk_is_split():
    long_body = "\n".join(f"    x{i} = {i}" for i in range(500))
    code = f"def big():\n{long_body}\n"
    drafts = chunk_file("app/big.py", code, max_chunk_chars=500)
    big_chunks = [d for d in drafts if d.symbol_name == "big"]
    assert len(big_chunks) > 1
    for chunk in big_chunks:
        assert len(chunk.code) <= 500 + 50  # small tolerance for the line that triggers the split


def test_blank_regions_are_skipped():
    code = "\n\n\n   \n\ndef add(a, b):\n    return a + b\n\n\n"
    drafts = chunk_file("app/foo.py", code, max_chunk_chars=4000)
    assert all(d.code.strip() for d in drafts)
