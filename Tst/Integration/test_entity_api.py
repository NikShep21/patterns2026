import pytest
from fastapi.testclient import TestClient

from main import app
from Src.Logics.settings_manager import settings_manager
from Src.Logics.storage_manager import storage_manager
from Src.Models.recipe_model import recipe_model


@pytest.fixture
def entity_api(monkeypatch, tmp_path):
    """Запускает API с отдельным хранилищем для каждого теста."""
    monkeypatch.setattr(settings_manager, "_settings_manager__instance", None)
    monkeypatch.setattr(storage_manager, "_storage_manager__instance", None)
    monkeypatch.setattr("main.LOG_FILE", tmp_path / "logs.txt")
    with TestClient(app) as client:
        yield client, storage_manager()


@pytest.mark.parametrize("kind", ("warehouse", "group", "range", "nomenclature", "recipe"))
def test_success_entity_api_creates_reads_updates_and_deletes(entity_api, kind):
    """Проверяет полный цикл CRUD для каждого типа записей."""
    client, storage = entity_api
    bodies = {
        "warehouse": {"address": "ул. Ленина, 10"},
        "group": {},
        "range": {"coefficient": 1},
        "nomenclature": {
            "full_name": "Новая позиция",
            "type": "Сырьё",
            "group": {"id": storage.groups[0].id},
            "range": {"id": storage.ranges[0].id},
        },
        "recipe": {
            "result": {"id": storage.recipes[-1].result.id},
            "ingredients": [
                {
                    "model_type": "recipe_ingredient_model",
                    "name": storage.nomenclature[0].name,
                    "nomenclature": {"id": storage.nomenclature[0].id},
                    "quantity": 1,
                    "gross_weight": 100,
                    "net_weight": 95,
                },
            ],
            "output_quantity": 1,
            "cooking_time": 10,
            "steps": ["Приготовить блюдо"],
        },
    }
    collection = f"/api/entities/{kind}"
    response = client.post(collection, json={"name": "Новая запись", **bodies[kind]})
    assert response.status_code == 201
    created = response.json()
    code = created["id"]
    url = f"{collection}/{code}"
    assert created in client.get(collection).json()
    assert client.get(url).json() == created

    response = client.patch(url, json={"name": "Другое имя", "id": "new-code"})
    assert response.status_code == 200
    updated = response.json()
    assert updated == {**created, "name": "Другое имя", "id": "new-code"}
    assert client.get(url).status_code == 404

    url = f"{collection}/new-code"
    assert client.get(url).json() == updated
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.patch(url, json={"name": "Новое имя"}).status_code == 404
    assert client.delete(url).status_code == 404


def test_success_entity_api_tracks_group_references_after_move_and_delete(entity_api):
    """Проверяет обновление входящих ссылок при переносе и удалении номенклатуры."""
    # Подготовка
    client, storage = entity_api
    for name in ("Группа А", "Группа Б"):
        assert client.post("/api/entities/group", json={"name": name}).status_code == 201
    first, second = storage.groups[-2:]
    first_url = f"/api/entities/group/{first.id}"
    second_url = f"/api/entities/group/{second.id}"
    response = client.post(
        "/api/entities/nomenclature",
        json={
            "name": "Новый товар",
            "full_name": "Новый товар",
            "type": "Сырьё",
            "group": {"id": first.id},
            "range": {"id": storage.ranges[0].id},
        },
    )
    assert response.status_code == 201
    item_url = f"/api/entities/nomenclature/{response.json()['id']}"
    assert client.delete(first_url).status_code == 409

    # Действие и проверка
    assert client.patch(item_url, json={"group": {"id": second.id}}).status_code == 200
    assert client.delete(first_url).status_code == 204
    assert client.delete(second_url).status_code == 409
    assert client.delete(item_url).status_code == 204
    assert client.delete(second_url).status_code == 204


def test_success_entity_api_preserves_links_when_editing_group(entity_api):
    """Разрешает обычную правку связанной группы, сохраняя её в номенклатуре."""
    client, storage = entity_api
    item = storage.nomenclature[0]
    group = item.group
    url = f"/api/entities/group/{group.id}"

    assert client.patch(url, json={"name": "Новое имя группы"}).status_code == 200
    assert item.group is group
    assert client.get(f"/api/entities/nomenclature/{item.id}").json()["group"]["name"] == "Новое имя группы"


@pytest.mark.parametrize("kind", ("range", "group", "nomenclature", "recipe"))
def test_fail_entity_api_blocks_deletion_and_id_change_with_references(entity_api, kind):
    """Отклоняет удаление и смену кода, пока на запись есть ссылки."""
    client, storage = entity_api
    entities = {
        "range": storage.ranges[0],
        "group": storage.nomenclature[0].group,
        "nomenclature": storage.recipes[0].ingredients[0].nomenclature,
        "recipe": storage.recipes[-1].ingredients[0].recipe,
    }
    url = f"/api/entities/{kind}/{entities[kind].id}"
    before = client.get(url).json()

    assert client.delete(url).status_code == 409
    assert client.patch(url, json={"id": "replacement-code"}).status_code == 409
    assert client.get(url).json() == before


def test_success_entity_api_removes_nomenclature_from_all_recipes(entity_api, tmp_path):
    """Удаляет яйцо из двух рецептов и пишет в лог по записи на рецепт."""
    client, storage = entity_api
    first = storage.recipes[0]
    egg = next(item for item in first.ingredients if item.nomenclature.name == "Яйцо")
    second = recipe_model("Другая карта", first.result, [egg], 1, 10, ["Смешать"])
    storage.add_recipe(second)
    item_id = egg.nomenclature.id
    item_url = f"/api/entities/nomenclature/{item_id}"
    remaining = [item.nomenclature.id for item in first.ingredients if item is not egg]

    assert client.delete(item_url).status_code == 204
    assert client.get(item_url).status_code == 404

    recipes = {recipe["id"]: recipe for recipe in client.get("/api/entities/recipe").json()}
    assert [item["nomenclature"]["id"] for item in recipes[first.id]["ingredients"]] == remaining
    assert recipes[second.id]["ingredients"] == []
    log = (tmp_path / "logs.txt").read_text(encoding="utf-8")
    for recipe in (first, second):
        assert f'Из карты "{recipe.name}" ({recipe.id}) удалён ингредиент "Яйцо"' in log


def test_fail_entity_api_keeps_recipe_when_item_has_stock_movements(entity_api):
    """Возвращает 409 при удалении муки со складскими движениями и сохраняет рецепт."""
    client, storage = entity_api
    recipe = storage.recipes[0]
    flour = recipe.ingredients[0].nomenclature
    flour_url = f"/api/entities/nomenclature/{flour.id}"
    recipe_url = f"/api/entities/recipe/{recipe.id}"
    before = client.get(recipe_url).json()

    assert client.delete(flour_url).status_code == 409
    assert client.get(flour_url).status_code == 200
    assert client.get(recipe_url).json() == before


def test_fail_entity_api_keeps_recipes_when_item_is_recipe_result(entity_api, tmp_path):
    """Запрещает удалять тесто для блинов, пока оно результат одной карты и ингредиент другой."""
    client, storage = entity_api
    dough_recipe, pancakes_recipe = storage.recipes
    dough = dough_recipe.result
    assert pancakes_recipe.ingredients[0].nomenclature is dough

    recipes_url = "/api/entities/recipe"
    item_url = f"/api/entities/nomenclature/{dough.id}"
    before = client.get(recipes_url).json()

    response = client.delete(item_url)

    assert response.status_code == 409
    assert client.get(item_url).status_code == 200
    assert client.get(recipes_url).json() == before
    log = (tmp_path / "logs.txt").read_text(encoding="utf-8")
    assert "удалён ингредиент" not in log


def test_fail_entity_api_rejects_packaging_as_existing_recipe_result(entity_api):
    """Проверяет конфликт при смене типа результата существующей карты."""
    # Подготовка
    client, storage = entity_api
    result = storage.recipes[-1].result
    url = f"/api/entities/nomenclature/{result.id}"
    before = client.get(url).json()

    # Действие
    response = client.patch(url, json={"type": "Упаковка"})

    # Проверка
    assert response.status_code == 409
    assert "Результатом технологической карты" in response.json()["detail"]
    assert client.get(url).json() == before


def test_fail_entity_api_rejects_incompatible_nested_recipe_result(entity_api):
    """Проверяет конфликт при смене результата вложенной карты."""
    # Подготовка
    client, storage = entity_api
    parent = storage.recipes[-1]
    nested = parent.ingredients[0].recipe
    url = f"/api/entities/recipe/{nested.id}"
    before = client.get(url).json()

    # Действие
    response = client.patch(url, json={"result": {"id": parent.result.id}})

    # Проверка
    assert response.status_code == 409
    assert "Результат вложенной карты" in response.json()["detail"]
    assert client.get(url).json() == before


def test_fail_entity_api_rejects_invalid_changes_without_modifying_storage(entity_api):
    """Сохраняет записи при неверной ссылке, цикле и недопустимом значении."""
    client, storage = entity_api
    gram, kilogram = storage.ranges[:2]
    range_url = f"/api/entities/range/{gram.id}"
    before = client.get(range_url).json()
    assert client.patch(range_url, json={"base_range": {"id": kilogram.id}}).status_code == 409
    assert client.patch(range_url, json={"coefficient": 0}).status_code == 400
    assert client.get(range_url).json() == before

    item = storage.nomenclature[0]
    item_url = f"/api/entities/nomenclature/{item.id}"
    before = client.get(item_url).json()
    assert client.patch(item_url, json={"group": {"id": "absent"}}).status_code == 400
    assert client.get(item_url).json() == before
