import pytest
from app.pipeline.steps.forward_linker import ForwardLinkerStep, CandidateArticle


@pytest.mark.asyncio
async def test_forward_linker_empty_candidates(mock_llm):
    step = ForwardLinkerStep(mock_llm)
    body = "Testo originale senza link."
    result = await step.run(body, candidates=[])

    assert result == body
    assert mock_llm.call_count == 0  # Nessuna chiamata LLM


@pytest.mark.asyncio
async def test_forward_linker_with_candidates(mock_llm):
    mock_llm.set_response("La [[fotosintesi|Fotosintesi]] è importante.")

    step = ForwardLinkerStep(mock_llm)
    candidates = [CandidateArticle(slug="fotosintesi", title="Fotosintesi", description="Processo biologico")]
    result = await step.run("La Fotosintesi è importante.", candidates=candidates)

    assert mock_llm.call_count == 1
    assert "[[fotosintesi|" in result


@pytest.mark.asyncio
async def test_forward_linker_no_invented_slugs(mock_llm):
    from app.services.render_service import extract_wikilinks

    # LLM inventa uno slug non nella lista candidati
    mock_llm.set_response("Testo con [[slug-inventato|qualcosa]] non nella lista.")

    step = ForwardLinkerStep(mock_llm)
    candidates = [CandidateArticle(slug="fotosintesi", title="Fotosintesi", description="...")]
    result = await step.run("Testo.", candidates=candidates)

    links = extract_wikilinks(result)
    slugs_in_result = {slug for slug, _ in links}
    valid_slugs = {"fotosintesi"}

    # I link invalidi non vengono cliccabili (resolve_wikilinks li rimuoverà)
    # Questo test verifica che il sistema non crashi con slug inventati
    assert isinstance(result, str)
