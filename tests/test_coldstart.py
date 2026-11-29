from __future__ import annotations

from app.schemas.recommendation import (
    HistoryItem,
    RecommendationRequest,
)
from app.usecases.recommendation import RecommendationUsecase
import pytest
from loguru import logger


def test_returns_popular_only(usecase: RecommendationUsecase):
    """
    Проверяет, что для пользователя без истории рекомендаций возвращаются
    только популярные треки, отсортированные по убыванию итоговой оценки.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    request = RecommendationRequest(user_id=999, history=[], limit=10)

    response = usecase.recommend(request)
    ids = [r.track_id for r in response]
    logger.debug(
        f"Получен ответ: количество={len(response)} идентификаторы={ids}"
    )

    # все популярные треки присутствуют
    expected_ids = {100, 101, 102, 103}
    logger.debug(
        f"Сравнение идентификаторов: "
        f"ожидаемые={expected_ids} фактические={set(ids)}"
    )
    assert set(ids) == expected_ids

    # отсортированы по убыванию final_score
    scores = [r.final_score for r in response]
    logger.debug(f"Проверка порядка сортировки: оценки={scores}")
    assert scores == sorted(scores, reverse=True)

    # у каждого трека источник "popular"
    for r in response:
        logger.debug(
            f"Проверка трека: track_id={r.track_id} источники={r.sources} "
            f"popularity_score={r.popularity_score}"
        )
        assert "popular" in r.sources
        assert r.popularity_score > 0


def test_with_history_uses_i2i_but_no_offline(
        usecase: RecommendationUsecase
):
    """
    Проверяет, что при наличии истории рекомендаций используются
    i2i-рекомендации с корректными оценками и источниками, при этом
    офлайн-каналы отсутствуют.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    request = RecommendationRequest(
        user_id=999,
        history=[HistoryItem(track_id=500)],
        limit=10,
    )
    response = usecase.recommend(request)
    by_id = {r.track_id: r for r in response}
    logger.debug(
        f"Получен ответ: количество={len(response)} "
        f"идентификаторы={by_id}"
    )

    # оба трека в выдаче
    expected_tracks = {600, 601}
    logger.debug(
        f"Проверка наличия треков: ожидаемые={expected_tracks} "
        f"фактические={by_id}")
    assert expected_tracks <= set(by_id)

    # 600 — максимум i2i: score=1.0, источник есть
    logger.debug(
        f"Проверка трека 600 (максимум i2i): i2i_score={by_id[600].i2i_score} "
        f"источники={by_id[600].sources}"
    )
    assert by_id[600].i2i_score == pytest.approx(1.0)
    assert "i2i" in by_id[600].sources

    # 601 — минимум i2i: score=0.0, источника нет
    logger.debug(
        f"Проверка трека 601 (минимум i2i): i2i_score={by_id[601].i2i_score} "
        f"источники={by_id[601].sources}"
    )
    assert by_id[601].i2i_score == 0.0
    assert "i2i" not in by_id[601].sources

    # офлайн-каналов нет ни у кого
    for tid in (600, 601):
        logger.debug(
            f"Проверка отсутствия офлайн-каналов: track_id={tid} "
            f"als_score={by_id[tid].als_score} источники={by_id[tid].sources}"
        )
        assert by_id[tid].als_score == 0.0
        assert "offline_ranked" not in by_id[tid].sources
