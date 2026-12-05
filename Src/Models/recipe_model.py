from Src.Core.Abstract import base_entity
from Src.Core.Exceptions import operation_error, validation_error
from Src.Core.Validator import validator
from Src.Models.nomenclature_model import nomenclature_model
from Src.Models.nomenclature_type import nomenclature_type
from Src.Models.recipe_ingredient_model import recipe_ingredient_model


class recipe_model(base_entity):
    """Модель технологической карты приготовления блюда."""

    api_name = "recipe"

    _allowed_result_types = (
        nomenclature_type.SEMI_FINISHED,
        nomenclature_type.DISH,
    )

    def __init__(
        self,
        name: str,
        result: nomenclature_model,
        ingredients: list[recipe_ingredient_model],
        output_quantity: int | float,
        cooking_time: int | float,
        steps: list[str],
    ):
        """Инициализирует технологическую карту."""
        super().__init__()
        self.name = name
        self.result = result
        self.ingredients = ingredients
        self.output_quantity = output_quantity
        self.cooking_time = cooking_time
        self.steps = steps

    @classmethod
    def from_dict(cls, data: dict) -> "recipe_model":
        """Восстанавливает технологическую карту с готовыми ингредиентами."""
        recipe = cls(
            name=data.get("name"),
            result=data.get("result"),
            ingredients=data.get("ingredients"),
            output_quantity=data.get("output_quantity"),
            cooking_time=data.get("cooking_time"),
            steps=data.get("steps"),
        )
        recipe._restore_id(data.get("id"))
        return recipe

    def references(self) -> tuple[base_entity, ...]:
        """Возвращает результат и ссылки из состава карты."""
        return (self.result,) + tuple(
            reference
            for ingredient in self.ingredients
            for reference in ingredient.references()
        )

    def validate_replacement(self, result: nomenclature_model) -> None:
        """Проверяет, что новый вид номенклатуры подходит результату карты."""
        if result.type not in self._allowed_result_types:
            raise validation_error(
                "Результатом технологической карты может быть "
                "только полуфабрикат или блюдо"
            )

    def validate_entity_update(self, current: base_entity, replacement: base_entity) -> None:
        """Проверяет, что изменение связанной записи допустимо для карты."""
        if isinstance(replacement, nomenclature_model) and self.result is current:
            self.validate_replacement(replacement)

        if isinstance(replacement, recipe_model):
            for ingredient in self.ingredients:
                if ingredient.recipe is current and replacement.result is not ingredient.nomenclature:
                    raise validation_error(
                        "Результат вложенной карты должен совпадать с номенклатурой ингредиента"
                    )

    @property
    def result(self) -> nomenclature_model:
        """Возвращает номенклатуру готового блюда."""
        return self.__result

    @result.setter
    def result(self, value: nomenclature_model):
        """Изменяет номенклатуру готового блюда."""
        validator.validate_type(value, nomenclature_model, "Результат")

        self.validate_replacement(value)
        self.__result = value

    @property
    def ingredients(self) -> tuple[recipe_ingredient_model, ...]:
        """Возвращает ингредиенты технологической карты."""
        return tuple(self.__ingredients)

    @ingredients.setter
    def ingredients(self, value: list[recipe_ingredient_model]):
        """Изменяет ингредиенты технологической карты."""
        validator.validate_type(value, list, "Ингредиенты")
        prepared_ingredients = []

        for ingredient in value:
            self.__validate_ingredient(ingredient, prepared_ingredients)
            prepared_ingredients.append(ingredient)

        self.__ingredients = prepared_ingredients

    def add_ingredient(self, value: recipe_ingredient_model) -> None:
        """Добавляет ингредиент в технологическую карту."""
        self.__validate_ingredient(value, self.__ingredients)
        self.__ingredients.append(value)

    def remove_ingredient(self, value: recipe_ingredient_model) -> None:
        """Исключает ингредиент из технологической карты."""
        validator.validate_type(value, recipe_ingredient_model, "Ингредиент")

        for index, ingredient in enumerate(self.__ingredients):
            if ingredient.nomenclature == value.nomenclature:

                self.__ingredients = (
                    self.__ingredients[:index] + self.__ingredients[index + 1:]
                )
                return

        raise operation_error(
            f"Ингредиент «{value.name}» отсутствует в технологической карте"
        )

    @property
    def output_quantity(self) -> int | float:
        """Возвращает количество единиц готового блюда."""
        return self.__output_quantity

    @output_quantity.setter
    def output_quantity(self, value: int | float):
        """Изменяет количество единиц готового блюда."""
        validator.validate_positive_number(value, "Количество на выходе")
        self.__output_quantity = value

    @property
    def cooking_time(self) -> int | float:
        """Возвращает время приготовления в минутах."""
        return self.__cooking_time

    @cooking_time.setter
    def cooking_time(self, value: int | float):
        """Изменяет время приготовления в минутах."""
        validator.validate_positive_number(value, "Время приготовления")
        self.__cooking_time = value

    @property
    def steps(self) -> tuple[str, ...]:
        """Возвращает последовательность приготовления."""
        return self.__steps

    @steps.setter
    def steps(self, value: list[str]):
        """Изменяет последовательность приготовления."""
        validator.validate_type(value, list, "Шаги приготовления")

        if not value:
            raise validation_error(
                "Поле «Шаги приготовления» не может быть пустым"
            )

        prepared_steps = []

        for step in value:
            validator.validate_required_string(step, "Шаг приготовления")
            prepared_steps.append(step.strip())

        self.__steps = tuple(prepared_steps)

    @property
    def gross_weight(self) -> int | float:
        """Рекурсивно вычисляет общий вес брутто всех ингредиентов."""
        return sum(
            ingredient.gross_weight for ingredient in self.__ingredients
        )

    @property
    def net_weight(self) -> int | float:
        """Рекурсивно вычисляет вес нетто без учёта упаковки."""
        return sum(
            ingredient.net_weight
            for ingredient in self.__ingredients
            if ingredient.nomenclature.type is not nomenclature_type.PACKAGING
        )

    def __validate_ingredient(
        self,
        value: recipe_ingredient_model,
        ingredients: list[recipe_ingredient_model],
    ) -> None:
        """Проверяет ингредиент перед добавлением в состав."""
        validator.validate_type(value, recipe_ingredient_model, "Ингредиент")

        if value.nomenclature == self.__result:
            raise validation_error(
                "Результат технологической карты не может быть её ингредиентом"
            )

        if value.recipe is not None and self.__contains_recipe(
            value.recipe,
            self,
        ):
            raise validation_error(
                "Вложенная технологическая карта образует циклическую зависимость"
            )

        if any(
            ingredient.nomenclature == value.nomenclature
            for ingredient in ingredients
        ):
            raise validation_error(
                f"Ингредиент «{value.name}» уже добавлен в технологическую карту"
            )

    @staticmethod
    def __contains_recipe(
        source: "recipe_model",
        target: "recipe_model",
        visited: set[str] | None = None,
    ) -> bool:
        """Проверяет наличие карты в дереве вложенных рецептов."""
        if source is target:
            return True

        if visited is None:
            visited = set()

        if source.id in visited:
            return False

        visited.add(source.id)

        return any(
            ingredient.recipe is not None
            and recipe_model.__contains_recipe(
                ingredient.recipe,
                target,
                visited,
            )
            for ingredient in source.ingredients
        )
