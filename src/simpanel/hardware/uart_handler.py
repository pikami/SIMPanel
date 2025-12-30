"""
UART Handler Module
Handles all UART communication with the SIM800L module using uasyncio.
"""

from machine import UART, Pin
import uasyncio as asyncio


class UARTHandler:
    """Handles UART communication with SIM800L using async operations"""

    def __init__(self, uart_id=0, baudrate=115200, tx_pin=0, rx_pin=1, on_data_received=None):
        """
        Initialize UART handler

        Args:
            uart_id: UART ID (default: 0)
            baudrate: Baud rate (default: 115200)
            tx_pin: TX pin number (default: 0)
            rx_pin: RX pin number (default: 1)
            on_data_received: Async callback function(data) called when data is received from UART
        """
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(tx_pin), rx=Pin(rx_pin))
        self.on_data_received = on_data_received
        self._running = False

    async def read(self):
        """
        Read available data from UART asynchronously

        Returns:
            bytes: Data read from UART, or None if no data available
        """
        # Poll for data with small delay to avoid blocking
        while not self.uart.any() and self._running:
            await asyncio.sleep(0.01)  # Small delay to yield to other tasks

        if self.uart.any():
            return self.uart.read()
        return None

    def write(self, data):
        """
        Write data to UART (synchronous, but fast)

        Args:
            data: bytes to write to UART
        """
        self.uart.write(data)

    async def process_loop(self):
        """
        Continuously process incoming UART data and call callback if data is received.
        This should be run as a task in the event loop.
        """
        self._running = True
        while self._running:
            try:
                data = await self.read()
                if data and self.on_data_received:
                    await self.on_data_received(data)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"UART processing error: {e}")
                await asyncio.sleep(0.1)

    def stop(self):
        """Stop the UART processing loop"""
        self._running = False

    def close(self):
        """Close the UART connection"""
        self.stop()
        # UART doesn't have a close method in MicroPython, but we can deinit
        try:
            self.uart.deinit()
        except:
            pass

