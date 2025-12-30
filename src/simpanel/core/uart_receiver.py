"""
UART Receiver Interface
Defines the interface for UART message receivers.
"""

import uasyncio as asyncio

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
