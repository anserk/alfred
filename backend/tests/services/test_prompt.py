from pathlib import Path

from services.prompt import load_system_prompt

REAL_PROMPTS_DIR = Path(__file__).parents[2] / "prompts"


def write_prompts(prompts_dir: Path, system: str, about_me: str | None = None) -> Path:
    (prompts_dir / "system.md").write_text(system)
    if about_me is not None:
        (prompts_dir / "about_me.md").write_text(about_me)
    return prompts_dir


def test_load_system_prompt_should_read_template_and_about_me(tmp_path: Path) -> None:
    # Arrange.
    prompts_dir = write_prompts(
        tmp_path, system="Hi $about_me, now $now", about_me="Al"
    )

    # Act.
    prompt = load_system_prompt(prompts_dir)

    # Assert.
    assert prompt.about_me == "Al"
    assert prompt.template.substitute(now="X", about_me=prompt.about_me) == (
        "Hi Al, now X"
    )


def test_load_system_prompt_should_fall_back_when_about_me_is_missing(
    tmp_path: Path,
) -> None:
    # Arrange.
    prompts_dir = write_prompts(tmp_path, system="$about_me $now")

    # Act.
    prompt = load_system_prompt(prompts_dir)

    # Assert.
    assert prompt.about_me == "(nothing yet)"


def test_load_system_prompt_should_keep_version_for_same_content(
    tmp_path: Path,
) -> None:
    # Arrange.
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    first_dir.mkdir()
    second_dir.mkdir()
    write_prompts(first_dir, system="same text $now")
    write_prompts(second_dir, system="same text $now")

    # Act.
    first = load_system_prompt(first_dir)
    second = load_system_prompt(second_dir)

    # Assert.
    assert first.version == second.version
    assert len(first.version) == 12


def test_load_system_prompt_should_change_version_when_content_changes(
    tmp_path: Path,
) -> None:
    # Arrange.
    prompts_dir = write_prompts(tmp_path, system="old text $now")
    old = load_system_prompt(prompts_dir)
    write_prompts(prompts_dir, system="new text $now")

    # Act.
    new = load_system_prompt(prompts_dir)

    # Assert.
    assert new.version != old.version


def test_load_system_prompt_should_ignore_about_me_for_version(
    tmp_path: Path,
) -> None:
    # Arrange.
    prompts_dir = write_prompts(tmp_path, system="text $now", about_me="old me")
    old = load_system_prompt(prompts_dir)
    write_prompts(prompts_dir, system="text $now", about_me="new me")

    # Act.
    new = load_system_prompt(prompts_dir)

    # Assert.
    # Personal edits must not look like a prompt change.
    assert new.version == old.version


def test_real_system_prompt_should_render_with_known_placeholders() -> None:
    # Arrange.
    prompt = load_system_prompt(REAL_PROMPTS_DIR)

    # Act.
    # substitute raises KeyError on an unknown placeholder (e.g. a typo like $nwo)
    # and ValueError on a stray "$".
    rendered = prompt.template.substitute(now="NOW_VALUE", about_me="ABOUT_VALUE")

    # Assert.
    assert "NOW_VALUE" in rendered
    assert "ABOUT_VALUE" in rendered
