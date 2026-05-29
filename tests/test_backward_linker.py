import pytest
from app.pipeline.steps.backward_linker import BackwardLinkerStep


@pytest.mark.asyncio
async def test_backward_linker_no_match(mock_llm):
    mock_llm.set_response("NESSUNA_MODIFICA")

    step = BackwardLinkerStep(mock_llm)
    result = await step.run(
        existing_body_md="Testo che non menziona l'argomento.",
        new_article_slug="clorofilla",
        new_article_title="Clorofilla",
        new_article_description="Pigmento delle piante",
    )
    assert result is None


@pytest.mark.asyncio
async def test_backward_linker_adds_link(mock_llm):
    updated = "La [[clorofilla|clorofilla]] è un pigmento verde."
    mock_llm.set_response(updated)

    step = BackwardLinkerStep(mock_llm)
    result = await step.run(
        existing_body_md="La clorofilla è un pigmento verde.",
        new_article_slug="clorofilla",
        new_article_title="Clorofilla",
        new_article_description="Pigmento delle piante",
    )
    assert result == updated
    assert "[[clorofilla|" in result


@pytest.mark.asyncio
async def test_backward_linker_strips_whitespace(mock_llm):
    mock_llm.set_response("  NESSUNA_MODIFICA  ")

    step = BackwardLinkerStep(mock_llm)
    result = await step.run(
        existing_body_md="Testo qualunque.",
        new_article_slug="x",
        new_article_title="X",
        new_article_description="X desc",
    )
    assert result is None  # strip() gestisce spazi extra
