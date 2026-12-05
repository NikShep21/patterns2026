from dataclasses import dataclass

from Src.Models.recipe_ingredient_model import recipe_ingredient_model
from Src.Models.recipe_model import recipe_model


@dataclass(frozen=True)
class recipe_cleanup_dto:
    """Рецепты и ингредиенты, которые нужно удалить из их состава."""

    ingredients: list[tuple[recipe_model, recipe_ingredient_model]]
