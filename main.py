from machine import SPI, UART, Pin
from utime import sleep
import sdcard, os, logger, network, socket

SPI_BUS = 1
PIN_SCK = 10
PIN_MISO = 12
PIN_MOSI = 11
PIN_CS = 13
SD_MOUNT_POINT = '/sd'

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

    # Open UART to SIM800L
    uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))

    # Create TCP <-> UART bridge
    PORT = 1234
    addr = socket.getaddrinfo('0.0.0.0', PORT)[0][-1]
    server = socket.socket()
    server.bind(addr)
    server.listen(5)  # Allow up to 5 queued connections
    server.setblocking(False)

    log.printLn("TCP server listening on port", PORT)

    clients = []  # List of connected clients

    while True:
        # Accept new clients
        try:
            client, client_addr = server.accept()
            log.printLn("Client connected from", client_addr)
            client.setblocking(False)
            clients.append(client)
        except:
            pass  # No new clients

        # Read from UART and forward to all TCP clients
        if uart.any():
            data = uart.read()
            log.printLn("UART -> TCP:", data)
            for c in clients:
                try:
                    c.send(data)
                except:
                    log.printLn("Client disconnected")
                    c.close()
                    clients.remove(c)

        # Read from TCP clients and forward to UART
        for c in clients[:]:  # Copy of list to safely remove while iterating
            try:
                data = c.recv(1024)
                if data:
                    log.printLn("TCP -> UART:", data)
                    uart.write(data)
            except:
                pass  # No data available or client disconnected

        sleep(0.01)

except Exception as e:
    print('An error occured:', e)
