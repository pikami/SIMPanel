from machine import SPI, Pin
import uasyncio as asyncio
import os, network
from src.simpanel.hardware import sdcard
from src.simpanel.core import logger
from src.simpanel.core.bridge import Bridge
from src.simpanel.core.module_status import ModuleStatus
from src.simpanel.network.web_server import WebServer

SPI_BUS = 1
PIN_SCK = 10
PIN_MISO = 12
PIN_MOSI = 11
PIN_CS = 13
SD_MOUNT_POINT = '/sd'
TCP_PORT = 1234

async def connect_wifi(ssid, password):
    """Connect to WiFi asynchronously"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, password)
    while not wlan.isconnected():
        print("Connecting to Wi-Fi...")
        await asyncio.sleep(1)
    print("Connected! IP:", wlan.ifconfig()[0])
    return wlan

async def main():
    """Main async function"""
    try:
        # Read Config
        config = {}
        with open(".env") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    key, value = line.split("=", 1)
                    config[key] = value
        print('WIFI_SSID:', config["WIFI_SSID"])

        # Connect to WIFI
        await connect_wifi(config["WIFI_SSID"], config["WIFI_PASS"])

        # Open SD card
        spi = SPI(SPI_BUS, sck=Pin(PIN_SCK), mosi=Pin(PIN_MOSI), miso=Pin(PIN_MISO))
        cs = Pin(PIN_CS)
        sd = sdcard.SDCard(spi, cs)
        vfs = os.VfsFat(sd)
        os.mount(vfs, SD_MOUNT_POINT)

        # List files on SD card
        print('Listing files on SD card:')
        print(os.listdir(SD_MOUNT_POINT))

        # Create logger
        log = logger.Logger('/sd/log', max_lines=100, max_files=3)

        # Sanity check
        log.printLn('Booted... Initiating cool stuff!')

        # Configure UART settings
        uart_config = {
            'uart_id': 0,
            'baudrate': 115200,
            'tx_pin': 0,
            'rx_pin': 1
        }

        # Create bridge connecting UART and TCP
        bridge = Bridge(uart_config, TCP_PORT, logger=log)
        log.printLn("TCP server listening on port", TCP_PORT)

        # Create and register ModuleStatus to parse UART messages
        module_status = ModuleStatus(logger=log)
        bridge.register_uart_receiver(module_status)
        log.printLn("ModuleStatus registered for UART message parsing")

        # Create and start web server
        web_server = WebServer(port=80, module_status=module_status, logger=log)
        await web_server.start()
        log.printLn("Web server started on port 80")

        # Start the bridge (this will run the async event loop)
        await bridge.run()

    except Exception as e:
        print('An error occured:', e)

if __name__ == '__main__':
    asyncio.run(main())
