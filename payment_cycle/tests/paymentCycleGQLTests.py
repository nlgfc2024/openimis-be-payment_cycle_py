from graphene import Schema
from graphene.test import Client

from core.models.openimis_graphql_test_case import openIMISGraphQLTestCase, BaseTestContext
from core.test_helpers import LogInHelper
from payment_cycle.models import PaymentCycle
from payment_cycle.schema import Query
from payment_cycle.services import PaymentCycleService
from payment_cycle.tests.data import service_add_payload

NAME_VALIDITY_QUERY = '''
query ($name: String!, $uuid: String) {
  paymentCycleNameValidity(name: $name, uuid: $uuid) { isValid errorMessage }
}
'''

SEARCH_QUERY = '''
query ($search: String) {
  paymentCycle(search: $search, isDeleted: false) { edges { node { code name } } }
}
'''


class PaymentCycleGQLTests(openIMISGraphQLTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = LogInHelper().get_or_create_user_api()
        cls.gql_client = Client(Schema(query=Query))
        cls.gql_context = BaseTestContext(cls.user)
        result = PaymentCycleService(cls.user).create(
            {**service_add_payload, 'code': 'GQLNAME', 'name': 'Harvest round'}
        )
        assert result['success'], result
        cls.cycle = PaymentCycle.objects.get(code='GQLNAME', is_deleted=False)

    def _execute(self, query, **variables):
        output = self.gql_client.execute(query, variables=variables, context=self.gql_context.get_request())
        self.assertIsNone(output.get('errors'))
        return output['data']

    def test_name_taken_by_another_cycle_is_invalid(self):
        data = self._execute(NAME_VALIDITY_QUERY, name='harvest ROUND')
        self.assertFalse(data['paymentCycleNameValidity']['isValid'])

    def test_own_name_is_valid_when_editing(self):
        data = self._execute(NAME_VALIDITY_QUERY, name='Harvest round', uuid=str(self.cycle.id))
        self.assertTrue(data['paymentCycleNameValidity']['isValid'])

    def test_unused_name_is_valid(self):
        data = self._execute(NAME_VALIDITY_QUERY, name='Planting round')
        self.assertTrue(data['paymentCycleNameValidity']['isValid'])

    def test_search_matches_name(self):
        data = self._execute(SEARCH_QUERY, search='harvest')
        codes = [edge['node']['code'] for edge in data['paymentCycle']['edges']]
        self.assertEqual(codes, ['GQLNAME'])
