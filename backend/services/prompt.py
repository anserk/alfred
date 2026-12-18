import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path
from string import Template

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SystemPrompt:
    template: Template
    version: str
    about_me: str


def load_system_prompt(prompts_dir: Path) -> SystemPrompt:
    raw = (prompts_dir / "system.md").read_text()
    about = prompts_dir / "about_me.md"
    about_me = about.read_text() if about.exists() else "(nothing yet)"
    version = hashlib.sha256(raw.encode()).hexdigest()[:12]
    logger.info("system prompt loaded, version=%s", version)
    return SystemPrompt(Template(raw), version, about_me)
