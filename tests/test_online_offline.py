from __future__ import annotations

from app.schemas.recommendation import (
    HistoryItem,
    RecommendationRequest,
)
import pytest
from loguru import logger
from app.usecases.recommendation import RecommendationUsecase


def test_personal_plus_history_merges_channels(usecase: RecommendationUsecase):
    """
    Проверяет, что при наличии и истории, и персональных данных рекомендации
    объединяют каналы als, i2i и offline_ranked, а скоры и источники
    согласованы между собой.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    # запуск метода:
    request = RecommendationRequest(
        user_id=2,
        history=[HistoryItem(track_id=500), HistoryItem(track_id=501)],
        limit=10,
    )
    response = usecase.recommend(request)
    by_id = {r.track_id: r for r in response}
    logger.debug(
        f"Получен ответ: количество={len(response)} идентификаторы={by_id}"
    )

    # проверка личных треков:
    ex_personal_tracks = {300, 301, 310, 311}
    logger.debug(
        f"Проверка наличия личных треков: ожидаемые={ex_personal_tracks} "
        f"фактические={by_id}"
    )
    assert ex_personal_tracks <= set(by_id)

    # проверка i2i треков
    ex_i2i_tracks = {600, 601, 602}
    logger.debug(
        f"Проверка наличия i2i-треков: ожидаемые={ex_i2i_tracks} "
        f"фактические={by_id}"
    )
    assert ex_i2i_tracks <= set(by_id)

    # проверка als-максимум:
    als_max = 300
    logger.debug(
        f"Проверка трека {als_max} (als-максимум): "
        f"als_score={by_id[als_max].als_score} "
        f"источники={by_id[als_max].sources}"
    )
    assert by_id[als_max].als_score == pytest.approx(1.0)
    assert "als" in by_id[als_max].sources

    # проверка als-минимум:
    als_min = 301
    logger.debug(
        f"Проверка трека {als_min} (als-минимум): "
        f"als_score={by_id[als_min].als_score} "
        f"источники={by_id[als_min].sources}"
    )
    assert by_id[als_min].als_score == 0.0
    assert "als" not in by_id[als_min].sources

    # проверка offline_ranked
    offline_ranked = 310
    logger.debug(
        f"Проверка трека {offline_ranked} (offline_ranked есть): "
        f"источники={by_id[offline_ranked].sources}"
    )
    assert "offline_ranked" in by_id[310].sources

    # проверка not_offline_ranked
    not_offline_ranked = 311
    logger.debug(
        f"Проверка трека {not_offline_ranked} (offline_ranked нет): "
        f"источники={by_id[not_offline_ranked].sources}"
    )
    assert "offline_ranked" not in by_id[not_offline_ranked].sources

    # проверка i2i-максимум
    i2i_max = 600
    logger.debug(
        f"Проверка трека {i2i_max} (i2i-максимум): "
        f"i2i_score={by_id[i2i_max].i2i_score} "
        f"источники={by_id[i2i_max].sources}"
    )
    assert by_id[i2i_max].i2i_score == pytest.approx(1.0)
    assert "i2i" in by_id[i2i_max].sources

    # проверка i2i-middle
    i2i_middle = 601
    logger.debug(
        f"Проверка трека {i2i_middle} (i2i-middle): "
        f"i2i_score={by_id[i2i_middle].i2i_score} "
        f"источники={by_id[i2i_middle].sources}"
    )
    assert 0.0 < by_id[i2i_middle].i2i_score < 1.0
    assert "i2i" in by_id[i2i_middle].sources

    # проверка i2i-минимум
    i2i_min = 602
    logger.debug(
        f"Проверка трека {i2i_min} (i2i-минимум): "
        f"i2i_score={by_id[i2i_min].i2i_score} "
        f"источники={by_id[i2i_min].sources}"
    )
    assert by_id[i2i_min].i2i_score == 0.0
    assert "i2i" not in by_id[i2i_min].sources

    # инвариант контракта для каналов, у которых есть поле в схеме
    for r in response:
        logger.debug(
            f"Проверка инварианта каналов: "
            f"track_id={r.track_id} источники={r.sources} "
            f"als_score={r.als_score} i2i_score={r.i2i_score} "
            f"popularity_score={r.popularity_score}"
        )
        assert ("als" in r.sources) is (r.als_score > 0), r
        assert ("i2i" in r.sources) is (r.i2i_score > 0), r
        assert ("popular" in r.sources) is (r.popularity_score > 0), r

    # скоры неотрицательны (регрессия на final_score=-0.225)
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


def test_history_tracks_excluded(usecase: RecommendationUsecase):
    """
    Проверяет, что треки из истории пользователя исключаются из итоговой
    выдачи рекомендаций.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    history = [HistoryItem(track_id=500), HistoryItem(track_id=501)]
    request = RecommendationRequest(user_id=2, history=history, limit=10)
    response = usecase.recommend(request)
    ids = {r.track_id for r in response}
    logger.debug(
        f"Проверка исключения треков из истории: ids={ids}"
    )
    assert 500 not in ids and 501 not in ids


def test_alpha_controls_channel_weight(usecase: RecommendationUsecase):
    """
    Проверяет, что параметр alpha управляет весом каналов: при alpha=0.0
    приоритет отдаётся онлайн-каналу (i2i), а при alpha=1.0 — офлайн-каналу.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    history = [HistoryItem(track_id=500)]

    request_online = RecommendationRequest(
        user_id=2,
        history=history,
        alpha=0.0,
        limit=10
    )
    logger.debug(f"Запрос online (alpha=0.0): запрос={request_online}")
    online = usecase.recommend(request_online)
    request_offline = RecommendationRequest(
        user_id=2,
        history=history,
        alpha=1.0,
        limit=10
    )
    logger.debug(f"Запрос offline (alpha=1.0): запрос={request_offline}")
    offline = usecase.recommend(request_offline)

    online_ids = [r.track_id for r in online]
    logger.debug(f"Online-выдача: идентификаторы={online_ids}")
    offline_ids = [r.track_id for r in offline]
    logger.debug(f"Offline-выдача: идентификаторы={offline_ids}")

    # при alpha=0 i2i-трек должен быть выше офлайн-трека
    online_pos = 300
    offline_pos = 600

    logger.debug(
        f"Проверка порядка (alpha=0.0): "
        f"позиция {online_ids.index(offline_pos)} "
        f"позиция {online_ids.index(online_pos)}"
    )
    assert online_ids.index(offline_pos) < online_ids.index(online_pos)
    # при alpha=1 — наоборот
    logger.debug(
        f"Проверка порядка (alpha=1.0): "
        f"позиция {offline_ids.index(online_pos)} "
        f"позиция {offline_ids.index(offline_pos)}"
    )
    assert offline_ids.index(online_pos) < offline_ids.index(offline_pos)


def test_limit_respected(usecase: RecommendationUsecase):
    """
    Проверяет, что количество возвращаемых рекомендаций не превышает
    заданное в запросе значение limit.

    :param usecase: Экземпляр сценария рекомендаций, предоставляющий метод
        recommend для получения списка треков.
    """
    request = RecommendationRequest(
        user_id=2,
        history=[HistoryItem(track_id=500)],
        limit=2,
    )
    response = usecase.recommend(request)
    ids = [r.track_id for r in response]
    logger.debug(
        f"Получен ответ: количество={len(response)} идентификаторы={ids}"
    )
    logger.debug(
        f"Проверка ограничения limit: limit={request.limit} фактическое "
        f"количество={len(response)}"
    )
    assert len(response) <= 2
