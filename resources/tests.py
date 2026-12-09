from django.test import SimpleTestCase
from django.urls import reverse


class ResourceURLTests(SimpleTestCase):
    def test_ewing_dashboard_url_exists(self):
        self.assertEqual(reverse("ewing_dashboard"), "/resources/ewing/")
