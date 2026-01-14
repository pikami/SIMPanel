from .uart_receiver import UARTReceiver
import re

class ModuleStatus(UARTReceiver):
    """
    Parses and stores status information from SIM800L module messages.
    Implements UARTReceiver interface to receive messages from the bridge.
    """

    def __init__(self, logger=None):
        """
        Initialize ModuleStatus

        Args:
            logger: Optional logger instance for logging parsed messages
        """
        self.logger = logger
        self.operator = None
        self.operator_mode = None
        self.operator_format = None
        self.signal_strength = None
        self.bit_error_rate = None
        self.network_registration_mode = None
        self.network_registration_status = None
        self.network_registration_lac = None
        self.network_registration_cid = None
        self.imei = None

    async def process(self, data):
        """
        Process incoming UART data and parse useful messages.

        Args:
            data: bytes received from UART
        """
        try:
            # Convert bytes to string for parsing
            if isinstance(data, bytes):
                message = data.decode('utf-8', 'ignore')
            else:
                message = str(data)

            if self._parse_cops(message):
                if self.logger:
                    self.logger.printLn("ModuleStatus: Parsed COPS.")
            elif self._parse_csq(message):
                if self.logger:
                    self.logger.printLn("ModuleStatus: Parsed CSQ.")
            elif self._parse_creg(message):
                if self.logger:
                    self.logger.printLn("ModuleStatus: Parsed CREG.")
            elif self._parse_gns(message):
                if self.logger:
                    self.logger.printLn("ModuleStatus: Parsed GNS.")

        except Exception as e:
            if self.logger:
                self.logger.printLn("ModuleStatus: Error parsing message:", e)
            else:
                print(f"ModuleStatus: Error parsing message: {e}")

    def _parse_cops(self, line):
        """
        Parse +COPS message (Current Operator Selection)
        Format: +COPS: <mode>[,<format>[,<oper>]]
        Examples:
            +COPS: 0,0,"OMNITEL"  (connected)
            +COPS: 0              (not connected)
        """
        pattern = r'\+COPS:\s*(\d+)(?:,(\d+))?(?:,"([^"]+)")?'
        match = re.search(pattern, line)
        if not match:
            return False

        self.operator_mode = int(match.group(1))
        self.operator = None
        self.operator_format = None
        if match.group(2):
            self.operator_format = int(match.group(2))
        if match.group(3):
            self.operator = match.group(3)
        return True

    def _parse_csq(self, line):
        """
        Parse +CSQ message (Signal Quality)
        Format: +CSQ: <rssi>,<ber>
        Examples:
            +CSQ: 9,9
            +CSQ: 15,0
        """
        pattern = r'\+CSQ:\s*(\d+),(\d+)'
        match = re.search(pattern, line)
        if not match:
            return False

        self.signal_strength = int(match.group(1))
        self.bit_error_rate = int(match.group(2))
        return True

    def _parse_creg(self, line):
        """
        Parse +CREG message (Network Registration)
        Format: +CREG: <n>,<status>[,<lac>,<cid>]
        Examples:
            +CREG: 2,1,"00AA","00BB"
            +CREG: 2,0
        """
        pattern = r'\+CREG:\s*(\d+),(\d+)(?:,"([^"]+)")?(?:,"([^"]+)")?'
        match = re.search(pattern, line)
        if not match:
            return False

        self.network_registration_mode = int(match.group(1))
        self.network_registration_status = int(match.group(2))
        self.network_registration_lac = None
        self.network_registration_cid = None
        if match.group(3):
            self.network_registration_lac = match.group(3)
        if match.group(4):
            self.network_registration_cid = match.group(4)
        return True

    def _parse_gns(self, payload):
        """
        Parse +GSN message (IMEI)
        Format: AT+GSN\r\n<sn>\r\n
        """
        pattern = r'AT\+GSN\r\n(\d+)\r\n'
        match = re.search(pattern, payload)
        if not match:
            return False

        self.imei = match.group(1)
        return True

    def get_status(self):
        """
        Get current module status as a dictionary.

        Returns:
            dict: Dictionary containing all parsed status information
        """
        return {
            'operator': self.operator,
            'operator_mode': self.operator_mode,
            'operator_format': self.operator_format,
            'signal_strength': self.signal_strength,
            'bit_error_rate': self.bit_error_rate,
            'network_registration_mode': self.network_registration_mode,
            'network_registration_status': self.network_registration_status,
            'network_registration_lac': self.network_registration_lac,
            'network_registration_cid': self.network_registration_cid,
            'imei': self.imei
        }

    def __str__(self):
        """String representation of module status"""
        status = self.get_status()
        parts = []
        for key, value in status.items():
            if value is not None:
                parts.append(f"{key}={value}")
        return f"ModuleStatus({', '.join(parts)})"
