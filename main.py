from machine import SPI, Pin
import uasyncio as asyncio
import os, network
from src.simpanel.hardware import sdcard
from src.simpanel.core import logger
from src.simpanel.core.bridge import Bridge
from src.simpanel.core.config import Config
from src.simpanel.core.module_status import ModuleStatus
from src.simpanel.core.sim_initializer import SimInitializer
from src.simpanel.core.status_collector import StatusCollector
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
        config = Config()
        config.load()
        print('WIFI_SSID:', config.get("WIFI_SSID"))

        # Connect to WIFI
        await connect_wifi(config.get("WIFI_SSID"), config.get("WIFI_PASS"))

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
        log = logger.Logger(
            base_path='/sd/log',
            max_lines=config.getInt("LOG_MAXLINES", 100),
            max_files=config.getInt("LOG_MAXFILES", 10)
        )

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

        # Create and start status collector background job
        status_collector = StatusCollector(
            uart_handler=bridge.uart,
            logger=log,
            interval=config.getInt("STATUS_COLLECTOR_INTERVAL", 30),
            command_delay=config.getFloat("STATUS_COLLECTOR_CMDDELAY", 2.0)
        )
        status_collector.start()
        log.printLn("StatusCollector started as background job")

        # Output init_commands
        log.printLn("Init commands:", config.get_init_commands())

        # Create and start sim initializer background job
        sim_initializer = SimInitializer(
            uart_handler=bridge.uart,
            config=config,
            module_status=module_status,
            command_delay=config.getFloat("INIT_CMD_CMDDELAY", 2.0),
            logger=log
        )
        sim_initializer.start()

        # Create and start web server
        web_server = WebServer(port=80, module_status=module_status, logger=log)
        await web_server.start()

        # Start the bridge (this will run the async event loop)
        await bridge.run()

    except Exception as e:
        print('An error occured:', e)

if __name__ == '__main__':
    asyncio.run(main())
