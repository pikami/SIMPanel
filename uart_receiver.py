"""
UART Receiver Interface and ModuleStatus
Defines the interface for UART message receivers and implements ModuleStatus for parsing module messages.
"""

import uasyncio as asyncio
import re


class UARTReceiver:
    """
    Interface/protocol for UART message receivers.
    Any class that wants to receive UART messages should implement the process method.
    """

    async def process(self, data):
        """
        Process incoming UART data.

        Args:
            data: bytes received from UART

        This method should be implemented by classes that want to receive UART messages.
        """
        raise NotImplementedError("Subclasses must implement process method")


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

        # Status fields - will be populated as messages are parsed
        self.operator = None  # e.g., "OMNITEL" from +COPS
        self.operator_mode = None  # e.g., 0 from +COPS: 0,0,"OMNITEL"
        self.operator_format = None  # e.g., 0 from +COPS: 0,0,"OMNITEL"

        # Add more fields as needed for other AT commands
        self.signal_strength = None
        self.network_registration = None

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

            # Split message into lines and process each line
            # Messages can contain multiple lines (e.g., AT command, response, OK)
            lines = message.split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue

                # Try to parse the line
                if self._parse_cops(line):
                    if self.logger:
                        self.logger.printLn("ModuleStatus: Parsed COPS:", line)
                # Add more parsers here as needed
                # elif self._parse_csq(line):
                #     ...
                # elif self._parse_creg(line):
                #     ...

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

        Args:
            line: String line to parse (should be a single line)

        Returns:
            bool: True if message was parsed successfully, False otherwise
        """
        # Search for +COPS: pattern anywhere in the line
        # Pattern matches: +COPS: followed by mode (required), format (optional), operator (optional)
        pattern = r'\+COPS:\s*(\d+)(?:,(\d+))?(?:,"([^"]+)")?'
        match = re.search(pattern, line)

        if match:
            self.operator_mode = int(match.group(1))

            # Format is optional
            if match.group(2):
                self.operator_format = int(match.group(2))
            else:
                self.operator_format = None

            # Operator name is optional
            if match.group(3):
                self.operator = match.group(3)
            else:
                self.operator = None

            return True

        return False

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
            'network_registration': self.network_registration,
        }

    def __str__(self):
        """String representation of module status"""
        status = self.get_status()
        parts = []
        for key, value in status.items():
            if value is not None:
                parts.append(f"{key}={value}")
        return f"ModuleStatus({', '.join(parts)})"

