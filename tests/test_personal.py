from __future__ import annotations

import pytest
from loguru import logger

from app.schemas.recommendation import RecommendationRequest
from app.usecases.recommendation import RecommendationUsecase


def test_offline_without_history(usecase: RecommendationUsecase):
    """
    Проверяет, что для пользователя без истории возвращаются
    офлайн-рекомендации (als и offline_ranked) с корректными скорами и
    источниками, без i2i-канала и без отрицательных значений.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    request = RecommendationRequest(user_id=1, history=[], limit=10)
    response = usecase.recommend(request)
    by_id = {r.track_id: r for r in response}

    ex_offline_tracks = {200, 201, 210, 211}
    logger.debug(
        f"Проверка наличия офлайн-треков: ожидаемые={ex_offline_tracks} "
        f"фактические={by_id}"
    )
    assert ex_offline_tracks <= set(by_id)

    # 200 — максимум ALS: score=1.0, источник есть
    als_max = 200
    logger.debug(
        f"Проверка трека {als_max} (als-максимум): "
        f"als_score={by_id[als_max].als_score} "
        f"источники={by_id[als_max].sources}"
    )
    assert by_id[als_max].als_score == pytest.approx(1.0)
    assert "als" in by_id[als_max].sources

    # 201 — минимум ALS: score=0.0, источника нет
    als_min = 201
    logger.debug(
        f"Проверка трека {als_min} (als-минимум): "
        f"als_score={by_id[als_min].als_score} "
        f"источники={by_id[als_min].sources}"
    )
    assert by_id[als_min].als_score == 0.0
    assert "als" not in by_id[als_min].sources

    # 210 — максимум offline_ranked: score=1.0
    offline_ranked = 210
    logger.debug(
        f"Проверка трека {offline_ranked} (offline_ranked-максимум): "
        f"i2i_score={by_id[offline_ranked].i2i_score} "
        f"источники={by_id[offline_ranked].sources}"
    )
    assert by_id[offline_ranked].i2i_score == 0.0
    assert "offline_ranked" in by_id[offline_ranked].sources

    # 211 — минимум offline_ranked: score=0.0
    offline_ranked_min = 211
    logger.debug(
        f"Проверка трека {offline_ranked_min} (offline_ranked-минимум): "
        f"источники={by_id[offline_ranked_min].sources}"
    )
    assert "offline_ranked" not in by_id[offline_ranked_min].sources

    # никаких отрицательных скоров — регрессия на баг из этого падения
    logger.debug(
        f"Проверка неотрицательности скоров: "
        f"final_score={[r.final_score for r in response]} "
        f"als_score={[r.als_score for r in response]} "
        f"i2i_score={[r.i2i_score for r in response]} "
        f"popularity_score={[r.popularity_score for r in response]}"
    )
    assert all(r.final_score >= 0.0 for r in response)
    assert all(r.als_score >= 0.0 for r in response)
    assert all(r.i2i_score >= 0.0 for r in response)
    assert all(r.popularity_score >= 0.0 for r in response)

    # i2i-канал не сработал (истории нет)
    logger.debug(
        f"Проверка отсутствия i2i-канала: "
        f"i2i_scores={[r.i2i_score for r in response]}"
    )
    assert all(r.i2i_score == 0.0 for r in response)


def test_no_negative_scores_for_partial_channel_coverage(
        usecase: RecommendationUsecase
):
    """
    Проверяет, что при неполном покрытии каналов все скоры рекомендаций лежат
    в допустимых неотрицательных границах, включая итоговую оценку.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    response = usecase.recommend(
        RecommendationRequest(user_id=1, history=[], limit=100)
    )
    logger.debug(f"Получен ответ: количество={len(response)}")
    for r in response:
        logger.debug(
            f"Проверка скоров трека: "
            f"track_id={r.track_id} источники={r.sources} "
            f"final_score={r.final_score} als_score={r.als_score} "
            f"i2i_score={r.i2i_score} popularity_score={r.popularity_score}"
        )
        assert 0.0 <= r.final_score <= 1.05, r
        assert 0.0 <= r.als_score <= 1.0, r
        assert 0.0 <= r.i2i_score <= 1.0, r
        assert 0.0 <= r.popularity_score <= 1.0, r


def test_offline_ranking_prefers_higher_offline_score(
        usecase: RecommendationUsecase
):
    """
    Проверяет, что при alpha=1.0 офлайн-ранжирование ставит треки с более
    высоким офлайн-скором выше в выдаче.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    request = RecommendationRequest(
        user_id=1, history=[], limit=10, alpha=1.0
    )
    response = usecase.recommend(request)
    ids = [r.track_id for r in response]
    logger.debug(
        f"Получен ответ: количество={len(response)} идентификаторы={ids}"
    )

    # 200 (als=0.9, rank1) должен быть выше 201 (als=0.5, rank2)
    logger.debug("Проверка порядка офлайн-ранжирования")
    assert ids.index(200) < ids.index(201)
