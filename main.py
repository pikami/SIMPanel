from machine import SPI, Pin
from utime import sleep
import sdcard, os, logger, network
from bridge import Bridge

SPI_BUS = 1
PIN_SCK = 10
PIN_MISO = 12
PIN_MOSI = 11
PIN_CS = 13
SD_MOUNT_POINT = '/sd'
TCP_PORT = 1234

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
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(config["WIFI_SSID"], config["WIFI_PASS"])
    while not wlan.isconnected():
        print("Connecting to Wi-Fi...")
        sleep(1)
    print("Connected! IP:", wlan.ifconfig()[0])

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

    # Main loop
    while True:
        bridge.process()
        sleep(0.01)

except Exception as e:
    print('An error occured:', e)
