import copy

from django.test import TestCase

from payment_cycle.models import PaymentCycle
from payment_cycle.tests.data import service_add_payload, service_update_payload
from payment_cycle.services import PaymentCycleService
from core.test_helpers import LogInHelper


class PaymentCycleServiceTests(TestCase):
    user = None
    service = None

    test_benefit_plan = None
    test_individual_1 = None
    test_individual_2 = None
    test_beneficiary_1 = None
    test_beneficiary_2 = None
    test_payment_plan = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = LogInHelper().get_or_create_user_api()
        cls.service = PaymentCycleService(cls.user)
        cls.query_all = PaymentCycle.objects.filter(is_deleted=False)

    def test_create_payment_cycle(self):
        result = self.service.create(service_add_payload)
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        uuid = result.get('data', {}).get('uuid', None)
        query = self.query_all.filter(uuid=uuid)
        self.assertEqual(query.count(), 1)

    def test_update_payment_cycle(self):
        result = self.service.create(service_add_payload)
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        uuid = result.get('data', {}).get('uuid')
        update_payload = copy.deepcopy(service_update_payload)
        update_payload['id'] = uuid
        result = self.service.update(update_payload)
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        query = self.query_all.filter(uuid=uuid)
        self.assertEqual(query.count(), 1)
        self.assertEqual(query.first().status, update_payload.get('status'))

    def test_create_rejects_end_date_before_start_date(self):
        payload = {**service_add_payload, 'code': 'ENDBEFORE', 'start_date': '2021-06-01', 'end_date': '2021-05-31'}
        result = self.service.create(payload)
        self.assertFalse(result.get('success', True))
        self.assertFalse(self.query_all.filter(code='ENDBEFORE').exists())

    def test_create_accepts_single_day_cycle(self):
        payload = {**service_add_payload, 'code': 'ONEDAY', 'start_date': '2021-06-01', 'end_date': '2021-06-01'}
        result = self.service.create(payload)
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))

    def test_update_rejects_end_date_before_start_date(self):
        result = self.service.create({**service_add_payload, 'code': 'UPDDATES'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        uuid = result['data']['uuid']
        result = self.service.update({**service_update_payload, 'id': uuid, 'code': 'UPDDATES', 'end_date': '2021-04-30'})
        self.assertFalse(result.get('success', True))
        self.assertEqual(str(self.query_all.get(uuid=uuid).end_date), '2021-06-01')

    def test_create_defaults_name_to_code(self):
        result = self.service.create({**service_add_payload, 'code': 'NONAME'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        self.assertEqual(self.query_all.get(code='NONAME').name, 'NONAME')

    def test_create_trims_name(self):
        result = self.service.create({**service_add_payload, 'code': 'TRIM', 'name': '  December round  '})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        self.assertEqual(self.query_all.get(code='TRIM').name, 'December round')

    def test_create_rejects_duplicate_name_ignoring_case(self):
        result = self.service.create({**service_add_payload, 'code': 'NAME1', 'name': 'January round'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        result = self.service.create({**service_add_payload, 'code': 'NAME2', 'name': 'january ROUND'})
        self.assertFalse(result.get('success', True))
        self.assertFalse(self.query_all.filter(code='NAME2').exists())

    def test_deleted_cycle_does_not_reserve_name(self):
        result = self.service.create({**service_add_payload, 'code': 'DEL1', 'name': 'February round'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        PaymentCycle.objects.filter(code='DEL1').update(is_deleted=True)
        result = self.service.create({**service_add_payload, 'code': 'DEL2', 'name': 'February round'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))

    def test_update_keeps_own_name_and_rejects_another_cycles_name(self):
        result = self.service.create({**service_add_payload, 'code': 'UPD1', 'name': 'March round'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        uuid = result['data']['uuid']
        self.service.create({**service_add_payload, 'code': 'UPD2', 'name': 'April round'})

        result = self.service.update({**service_update_payload, 'id': uuid, 'code': 'UPD1', 'name': 'March round'})
        self.assertTrue(result.get('success', False), result.get('detail', "No details provided"))
        result = self.service.update({**service_update_payload, 'id': uuid, 'code': 'UPD1', 'name': 'April round'})
        self.assertFalse(result.get('success', True))
        self.assertEqual(self.query_all.get(uuid=uuid).name, 'March round')
