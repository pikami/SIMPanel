import unittest
from ...core.module_status import ModuleStatus

class TestModuleStatus(unittest.TestCase):

    def test_parse_cops(self):
        status = ModuleStatus()
        payload = "AT+COPS?\r\r\n+COPS: 1,2,\"OMNITEL\"\r\n\r\nOK"
        self.assertTrue(status._parse_cops(payload))
        self.assertEqual(status.operator_mode, 1)
        self.assertEqual(status.operator_format, 2)
        self.assertEqual(status.operator, "OMNITEL")

    def test_parse_csq(self):
      status = ModuleStatus()
      payload = "AT+CSQ\r\n+CSQ: 1,2\r\n\r\nOK"
      self.assertTrue(status._parse_csq(payload))
      self.assertEqual(status.signal_strength, 1)
      self.assertEqual(status.bit_error_rate, 2)

    def test_parse_creg(self):
      status = ModuleStatus()
      payload = "AT+CREG?\r\n+CREG: 1,2,\"00AA\",\"00BB\"\r\n\r\nOK"
      self.assertTrue(status._parse_creg(payload))
      self.assertEqual(status.network_registration_mode, 1)
      self.assertEqual(status.network_registration_status, 2)
      self.assertEqual(status.network_registration_lac, "00AA")
      self.assertEqual(status.network_registration_cid, "00BB")

      payload = "AT+CREG?\r\r\n+CREG: 0,1\r\n\r\nOK\r\n"
      self.assertTrue(status._parse_creg(payload))
      self.assertEqual(status.network_registration_mode, 0)
      self.assertEqual(status.network_registration_status, 1)
      self.assertIsNone(status.network_registration_lac)
      self.assertIsNone(status.network_registration_cid)

    def test_parse_gns(self):
      status = ModuleStatus()
      payload = "AT+GSN\r\n123456789012345\r\n\r\nOK\r\n"
      self.assertTrue(status._parse_gns(payload))
      self.assertEqual(status.imei, "123456789012345")

if __name__ == '__main__':
    unittest.main()
