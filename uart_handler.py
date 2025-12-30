"""
UART Handler Module
Handles all UART communication with the SIM800L module.
"""

from machine import UART, Pin
from utime import sleep


class UARTHandler:
    """Handles UART communication with SIM800L"""
    
    def __init__(self, uart_id=0, baudrate=115200, tx_pin=0, rx_pin=1, on_data_received=None):
        """
        Initialize UART handler
        
        Args:
            uart_id: UART ID (default: 0)
            baudrate: Baud rate (default: 115200)
            tx_pin: TX pin number (default: 0)
            rx_pin: RX pin number (default: 1)
            on_data_received: Callback function(data) called when data is received from UART
        """
        self.uart = UART(uart_id, baudrate=baudrate, tx=Pin(tx_pin), rx=Pin(rx_pin))
        self.on_data_received = on_data_received
        
    def read(self):
        """
        Read available data from UART
        
        Returns:
            bytes: Data read from UART, or None if no data available
        """
        if self.uart.any():
            return self.uart.read()
        return None
    
    def write(self, data):
        """
        Write data to UART
        
        Args:
            data: bytes to write to UART
        """
        self.uart.write(data)
    
    def process(self):
        """
        Process incoming UART data and call callback if data is received.
        Should be called periodically in the main loop.
        """
        data = self.read()
        if data and self.on_data_received:
            self.on_data_received(data)
    
    def close(self):
        """Close the UART connection"""
        # UART doesn't have a close method in MicroPython, but we can deinit
        try:
            self.uart.deinit()
        except:
            pass

