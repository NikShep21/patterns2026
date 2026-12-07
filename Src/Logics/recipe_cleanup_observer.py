from copy import copy

from Src.Core.abstract_observer import abstract_observer
from Src.Core.Exceptions import validation_error
from Src.Core.event_type import event_type
from Src.Dtos.log_event_dto import log_event_dto
from Src.Dtos.recipe_cleanup_dto import recipe_cleanup_dto
from Src.Logics.observer import log_events
from Src.Logics.storage_manager import storage_manager


class recipe_cleanup_observer(abstract_observer):
    """Убирает удаляемую номенклатуру из рецептов."""

    def __init__(self, storage: storage_manager):
        """Сохраняет хранилище рецептов."""
        self.__storage = storage

    def handler(self, event: event_type, params: object) -> None:
        """Убирает ингредиенты из рецептов и пишет об этом в лог."""
        if not isinstance(params, recipe_cleanup_dto):
            raise validation_error("Ожидаются данные очистки рецептов")
        for recipe, ingredient in params.ingredients:
            replacement = copy(recipe)
            replacement.remove_ingredient(ingredient)
            self.__storage.apply_update(recipe, replacement)
            log_events.create(
                event_type.CRUD,
                log_event_dto(
                    f'Из карты "{recipe.name}" ({recipe.id}) удалён ингредиент '
                    f'"{ingredient.nomenclature.name}" ({ingredient.nomenclature.id})'
                ),
            )
