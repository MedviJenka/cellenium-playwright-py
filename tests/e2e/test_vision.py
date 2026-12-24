import pytest
from settings import get_config
from src.core.ai.vision import run_vision_agent
from src.core.engine.page_engine import PageEngine
from src.functions.logger import Logger


log = Logger(name='vision sanity')

pytestmark = [
    pytest.mark.vision,
    pytest.mark.skipif(get_config().OPENAI_API_KEY is None, reason="OPENAI_API_KEY is not set"),
]


def test_dashboard_is_recognized(logged_in: PageEngine) -> None:
    screenshot = logged_in.get_screenshot()

    result = run_vision_agent(prompt='what is displayed? list the customer names in the table', image=[screenshot])

    log.fire(f'ai response:\n{result.output.human_language}')
    assert result.output.confidence_level > 80, f'confidence level is {result.output.confidence_level}'
    assert any("Ada Lovelace" in name for name in result.output.names), result.output.names
