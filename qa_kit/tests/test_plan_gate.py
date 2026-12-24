"""Plants mistakes in a small plan and checks that the plan gate finds each one."""

import pytest

from qa_kit import listing, plan

RULES = """## Cart
| Rule | What must be true | Priority |
| --- | --- | --- |
| CRT-01 | The total is right. | P1 |
| CRT-02 | The cart keeps ten lines. | P2 |
"""
GOOD = """
@rule("CRT-01", "The total is right.")
def test_total():
    pass
"""
BROWSER = "test('ten lines', rule('CRT-02', 'The cart keeps ten lines.'), async () => {});\n"


@pytest.fixture
def project(tmp_path):
    """Writes a tiny project and reads its plan."""

    def build(python=GOOD, browser=BROWSER, rules=RULES, target=99):
        suites = tmp_path / "suites"
        suites.mkdir(exist_ok=True)
        (tmp_path / "rules.md").write_text(rules)
        (suites / "test_cart.py").write_text(python)
        (suites / "cart.spec.js").write_text(browser)
        return plan.read(tmp_path / "rules.md", suites, target)

    return build


def test_a_complete_plan_passes(project):
    done = project()
    assert done.problems == []
    assert done.coverage == 100


def test_a_rule_without_a_test_is_found(project):
    assert project(browser="").problems == [
        "50.0% of the rules have a test, the target is 99%",
        "CRT-02 has no test: The cart keeps ten lines.",
    ]


def test_a_p1_rule_needs_a_test_even_when_the_target_is_met(project):
    assert project(python="", target=50).problems == ["CRT-01 has no test: The total is right."]


def test_a_test_without_a_rule_is_found(project):
    found = project(
        python=GOOD + "\ndef test_something():\n    pass\n",
        browser=BROWSER + "test('no rule', async () => {});\n",
    ).problems
    assert found == ["suites/cart.spec.js::no rule names no rule", "suites/test_cart.py::test_something names no rule"]


def test_a_quote_with_old_words_is_found(project):
    changed = RULES.replace("The total is right.", "The total is right and in SAR.")
    assert project(rules=changed).problems == [
        "suites/test_cart.py::test_total quotes old words of CRT-01, read the rule and the test again"
    ]


def test_a_rule_that_does_not_exist_is_found(project):
    unknown = GOOD + '\n@rule("CRT-09", "Anything.")\ndef test_other():\n    pass\n'
    assert project(python=unknown).problems == [
        "suites/test_cart.py::test_other names CRT-09, which is not in the rules file"
    ]


def test_the_same_rule_twice_is_refused(project):
    with pytest.raises(ValueError, match="CRT-01 is in the rules file twice"):
        project(rules=RULES + "| CRT-01 | Again. | P1 |\n")


def test_a_quote_kept_in_a_constant_is_read(project):
    python = 'QUOTE = "The total is right."\n\n@rule("CRT-01", QUOTE)\ndef test_total():\n    pass\n'
    browser = "const TEN = 'The cart keeps ten lines.';\n\ntest('ten', rule('CRT-02', TEN), async () => {});\n"
    assert project(python, browser).problems == []


def test_a_quote_over_several_lines_is_read(project):
    browser = "test(\n  'ten',\n  rule(\n    'CRT-02',\n    'The cart keeps ten lines.',\n  ),\n  async () => {},\n);\n"
    assert project(browser=browser).problems == []


def test_only_a_clean_plan_with_a_reviewer_is_locked(project, tmp_path):
    with pytest.raises(ValueError, match="open problems"):
        plan.lock(project(browser=""), "A reviewer", [], tmp_path)
    with pytest.raises(ValueError, match="reviewer's name"):
        plan.lock(project(), "  ", [], tmp_path)
    assert plan.lock(project(), "A reviewer", [], tmp_path)["fingerprint"] == plan.locked(tmp_path)["fingerprint"]


def test_a_changed_line_of_test_code_breaks_the_lock(project, tmp_path):
    kept = plan.lock(project(), "Mona", [], tmp_path)
    weaker = project(python=GOOD.replace("pass", "assert True"))
    assert plan.lock_problems(weaker, kept) == ["the rules or the tests changed after Mona locked the plan"]


def test_a_commented_out_browser_test_does_not_count(project):
    assert "CRT-02 has no test: The cart keeps ten lines." in project(browser=f"/*\n{BROWSER}*/\n").problems


def test_the_runners_and_the_code_must_agree(project):
    cases = ["suites/test_cart.py::test_total[a]", "suites/test_cart.py::TestMoney::test_hidden"]
    assert listing.problems(project(), cases) == [
        "suites/test_cart.py::TestMoney::test_hidden runs but names no rule",
        "suites/cart.spec.js::ten lines is in the code but does not run",
    ]


def test_a_browser_title_may_have_brackets():
    assert (
        listing.base("suites/a.spec.js::Arabic [ar] reads well [webkit]") == "suites/a.spec.js::Arabic [ar] reads well"
    )
    assert listing.base("suites/test_a.py::test_total[[1]-x]") == "suites/test_a.py::test_total"
