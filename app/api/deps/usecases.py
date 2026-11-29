from typing import Annotated

from fastapi import Depends, Request

from app.usecases.recommendation import RecommendationUsecase


def get_recommendation_usecase(request: Request) -> RecommendationUsecase:
    """
    :param request:
    :return: Экземпляр RecommendationUsecase.
    """
    return request.app.state.recommendation_service


RecommendUsecaseDep = Annotated[
    RecommendationUsecase,
    Depends(get_recommendation_usecase)
]
