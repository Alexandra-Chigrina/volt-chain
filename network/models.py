from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class NetworkNode(models.Model):
    """
    Звено сети продаж электроники.
    Примечания:
        - Для узла типа "Завод" поле "supplier" всегда "NULL"
    """

    NODE_TYPE = [
        ("factory", "Завод"),
        ("retail", "Розничная сеть"),
        ("ie", "Индивидуальный предприниматель"),
    ]

    type = models.CharField(
        max_length=16, choices=NODE_TYPE, verbose_name="Тип узла сети"
    )
    name = models.CharField(max_length=255, verbose_name="Название звена")

    email = models.EmailField(verbose_name="Email")
    country = models.CharField(max_length=100, db_index=True, verbose_name="Страна")
    city = models.CharField(max_length=100, db_index=True, verbose_name="Город")
    street = models.CharField(max_length=100, verbose_name="Улица")
    house_number = models.CharField(max_length=50, verbose_name="Номер дома")

    supplier = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="clients",
        help_text="Предыдущий по иерархии поставщик оборудования",
        verbose_name="Поставщик",
    )

    debt_to_supplier = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Задолженность перед поставщиком в денежном выражении",
        verbose_name="Задолженность перед поставщиком",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Звено сети"
        verbose_name_plural = "Звенья сети"

    def __str__(self):  # pragma: no cover
        return f"{self.name} ({self.type})"

    @property
    def is_factory(self):
        """Возвращает "True", если узел - завод."""
        return self.type == "factory"

    @property
    def level(self):
        """Вычисляет уровень узла в иерархии."""

        if self.is_factory:
            return 0

        node = self
        steps = 0
        visited = set()
        MAX_STEPS = 2

        while node and not node.is_factory:
            key = node.pk if node.pk is not None else id(node)
            if key in visited:
                return -1
            visited.add(key)

            node = node.supplier
            steps += 1
            if steps > MAX_STEPS:
                return -1

        if node is None:
            return -1

        return steps

    def clean(self):
        """Валидирует бизнес-правила до сохранения."""

        if self.is_factory and self.supplier is not None:
            raise ValidationError({"supplier": "Завод не должен иметь поставщика."})

        if self.pk and self.supplier_id == self.pk:
            raise ValidationError(
                {"supplier": "Узел не может ссылаться на самого себя."}
            )

        node = self
        steps = 0
        visited = set()
        MAX_STEPS = 2

        while node is not None and not node.is_factory:
            key = node.pk if node.pk is not None else id(node)
            if key in visited:
                raise ValidationError(
                    {"supplier": "Обнаружен цикл в цепочке поставщиков."}
                )
            visited.add(key)

            node = node.supplier
            steps += 1
            if steps > MAX_STEPS:
                raise ValidationError(
                    {"supplier": "Глубина иерархии не может превышать 3 уровня (0–2)."}
                )

        if node is None:
            raise ValidationError(
                {"supplier": "Цепочка поставщиков должна заканчиваться «заводом»."}
            )


class Product(models.Model):
    """Продукт, закреплённый за конкретным узлом сети."""

    owner = models.ForeignKey(
        NetworkNode,
        on_delete=models.CASCADE,
        related_name="products",
        help_text="Звено сети, у которого этот продукт находится в ассортименте",
        verbose_name="Владелец/продавец товара",
    )
    title = models.CharField(max_length=255, verbose_name="Наименование продукта")
    model = models.CharField(max_length=255, verbose_name="Модель/модификация")
    release_date = models.DateField(verbose_name="Дата выхода на рынок")

    class Meta:
        ordering = ("title",)
        verbose_name = "Продукт"
        verbose_name_plural = "Продукты"

    def __str__(self):
        return f"{self.title} - {self.model}"
