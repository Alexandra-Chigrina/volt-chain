from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from network.models import NetworkNode, Product

User = get_user_model()


class NetworkModelTests(TestCase):
    def setUp(self):
        self.factory = NetworkNode.objects.create(
            type="factory",
            name="F",
            email="f@x.com",
            country="RU",
            city="Moscow",
            street="A",
            house_number="1",
        )
        self.retail = NetworkNode.objects.create(
            type="retail",
            name="R",
            email="r@x.com",
            country="RU",
            city="Moscow",
            street="B",
            house_number="2",
            supplier=self.factory,
        )
        self.ie = NetworkNode.objects.create(
            type="ie",
            name="I",
            email="i@x.com",
            country="RU",
            city="Moscow",
            street="C",
            house_number="3",
            supplier=self.retail,
        )

    def test_levels(self):
        self.assertEqual(self.factory.level, 0)
        self.assertEqual(self.retail.level, 1)
        self.assertEqual(self.ie.level, 2)

    def test_non_factory_without_supplier_is_invalid(self):
        node = NetworkNode(
            type="retail",
            name="NoSup",
            email="n@x.com",
            country="RU",
            city="SPB",
            street="S",
            house_number="1",
            supplier=None,
        )
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_too_deep_level_invalid(self):
        node = NetworkNode(
            type="retail",
            name="TooDeep",
            email="d@x.com",
            country="RU",
            city="MSK",
            street="S",
            house_number="2",
            supplier=self.ie,
        )
        with self.assertRaises(ValidationError):
            node.full_clean()

    def test_debt_non_negative_constraint(self):
        self.retail.debt_to_supplier = Decimal("-1.00")
        with self.assertRaises(ValidationError):
            self.retail.full_clean()


class NetworkNodeAPITests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            email="staff@example.com", password="pass1234"
        )
        self.staff.is_active = True
        self.staff.is_staff = True
        self.staff.save()

        self.user = User.objects.create_user(
            email="user@example.com", password="pass1234"
        )
        self.user.is_active = True
        self.user.is_staff = False
        self.user.save()

        self.list_url = reverse("network:nodes-list")  # /nodes/

        self.factory = NetworkNode.objects.create(
            type="factory",
            name="ACME Factory",
            email="f@acme.com",
            country="RU",
            city="Moscow",
            street="Lenina",
            house_number="1",
        )

    def test_nodes_requires_auth(self):
        resp = self.client.get(self.list_url)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_nodes_forbidden_for_non_staff(self):
        self.client.force_authenticate(user=self.user)
        resp = self.client.get(self.list_url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_retail_ok(self):
        self.client.force_authenticate(user=self.staff)
        data = {
            "type": "retail",
            "name": "ACME Retail",
            "email": "retail@acme.com",
            "country": "RU",
            "city": "Moscow",
            "street": "Tverskaya",
            "house_number": "10",
            "supplier": self.factory.id,
        }
        resp = self.client.post(self.list_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
        retail_id = resp.data["id"]

        data_ie = {
            "type": "ie",
            "name": "IE Ivanov",
            "email": "ie@ivanov.com",
            "country": "RU",
            "city": "Moscow",
            "street": "Arbat",
            "house_number": "5",
            "supplier": retail_id,
        }
        resp2 = self.client.post(self.list_url, data_ie, format="json")
        self.assertEqual(resp2.status_code, status.HTTP_201_CREATED, resp2.data)

    def test_factory_with_supplier_rejected(self):
        self.client.force_authenticate(user=self.staff)
        data = {
            "type": "factory",
            "name": "Bad Factory",
            "email": "bad@factory.com",
            "country": "RU",
            "city": "Moscow",
            "street": "X",
            "house_number": "1",
            "supplier": self.factory.id,
        }
        resp = self.client.post(self.list_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Завод не должен иметь поставщика", str(resp.data))

    def test_non_factory_without_supplier_rejected(self):
        self.client.force_authenticate(user=self.staff)
        data = {
            "type": "retail",
            "name": "Broken Retail",
            "email": "broken@retail.com",
            "country": "RU",
            "city": "SPB",
            "street": "Nevsky",
            "house_number": "99",
            # no supplier
        }
        resp = self.client.post(self.list_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(
            "Цепочка поставщиков должна заканчиваться «заводом»", str(resp.data)
        )

    def test_too_deep_rejected(self):
        self.client.force_authenticate(user=self.staff)

        retail = NetworkNode.objects.create(
            type="retail",
            name="R",
            email="r@x.com",
            country="RU",
            city="Moscow",
            street="B",
            house_number="2",
            supplier=self.factory,
        )
        ie = NetworkNode.objects.create(
            type="ie",
            name="I",
            email="i@x.com",
            country="RU",
            city="Moscow",
            street="C",
            house_number="3",
            supplier=retail,
        )

        data = {
            "type": "retail",
            "name": "Too Deep",
            "email": "deep@x.com",
            "country": "RU",
            "city": "Moscow",
            "street": "Deep",
            "house_number": "99",
            "supplier": ie.id,
        }
        resp = self.client.post(self.list_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Глубина иерархии", str(resp.data))

    def test_filter_by_country(self):
        self.client.force_authenticate(user=self.staff)
        NetworkNode.objects.create(
            type="factory",
            name="F-PL",
            email="fpl@x.com",
            country="PL",
            city="Warsaw",
            street="M",
            house_number="1",
        )
        resp = self.client.get(self.list_url + "?country=RU")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(all(item["country"].lower() == "ru" for item in resp.data))

    def test_debt_read_only_on_update(self):
        self.client.force_authenticate(user=self.staff)
        retail = NetworkNode.objects.create(
            type="retail",
            name="R2",
            email="r2@x.com",
            country="RU",
            city="Moscow",
            street="B",
            house_number="2",
            supplier=self.factory,
            debt_to_supplier=Decimal("10.00"),
        )
        url = reverse("network:nodes-detail", args=(retail.id,))
        resp = self.client.patch(
            url, {"debt_to_supplier": "999.99", "name": "R2-upd"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.data)
        retail.refresh_from_db()
        self.assertEqual(
            str(retail.debt_to_supplier), "10.00"
        )  # значение осталось прежним
        self.assertEqual(retail.name, "R2-upd")


class ProductAPITests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            email="staff@example.com", password="pass1234"
        )
        self.staff.is_active = True
        self.staff.is_staff = True
        self.staff.save()
        self.client.force_authenticate(user=self.staff)

        self.list_url = reverse("network:products-list")

        self.factory = NetworkNode.objects.create(
            type="factory",
            name="F",
            email="f@x.com",
            country="RU",
            city="Moscow",
            street="A",
            house_number="1",
        )
        self.retail = NetworkNode.objects.create(
            type="retail",
            name="R",
            email="r@x.com",
            country="RU",
            city="Moscow",
            street="B",
            house_number="2",
            supplier=self.factory,
        )

    def test_product_crud(self):
        # create
        data = {
            "title": "ACME Phone",
            "model": "A1",
            "release_date": "2024-09-01",
            "owner": self.retail.id,
        }
        resp = self.client.post(self.list_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
        pid = resp.data["id"]

        # list
        resp = self.client.get(self.list_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(any(p["id"] == pid for p in resp.data))

        # retrieve
        detail = reverse("network:products-detail", args=(pid,))
        resp = self.client.get(detail)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["owner"], self.retail.id)

        # patch
        resp = self.client.patch(detail, {"model": "A1-2025"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["model"], "A1-2025")

        # delete
        resp = self.client.delete(detail)
        self.assertIn(
            resp.status_code, (status.HTTP_204_NO_CONTENT, status.HTTP_200_OK)
        )
        self.assertFalse(Product.objects.filter(pk=pid).exists())
