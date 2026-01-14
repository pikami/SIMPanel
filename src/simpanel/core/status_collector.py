import uasyncio as asyncio

class StatusCollector:
    """
    Background job that periodically sends status collection AT commands
    to the SIM module and waits for responses.
    """

    def __init__(self, uart_handler, logger=None, interval=30, command_delay=1.0, rare_commands_every_n_cycles=10):
        """
        Initialize StatusCollector

        Args:
            uart_handler: UARTHandler instance to send commands to
            logger: Optional logger instance for logging
            interval: Interval in seconds between status collection cycles (default: 30)
            command_delay: Delay in seconds between commands in a cycle (default: 1.0)
        """
        self.uart_handler = uart_handler
        self.logger = logger
        self.interval = interval
        self.command_delay = command_delay
        self.rare_commands_every_n_cycles = rare_commands_every_n_cycles
        self.current_cycle = 0
        self._running = False
        self._task = None

        # List of AT commands to send for status collection
        # Commands are sent in order, with command_delay between each
        self.status_commands = [
            "AT+COPS?\r\n",      # Current operator selection
            "AT+CSQ\r\n",        # Signal quality
            "AT+CREG?\r\n",      # Network registration
        ]

        # List of AT commands to send less often
        self.rare_status_commands = [
            "AT+GSN\r\n"
        ]

    async def _send_command(self, command):
        """
        Send a command to UART

        Args:
            command: Command string to send (should include \r\n)
        """
        if self.logger:
            self.logger.printLn("StatusCollector: Sending", command.strip())
        self.uart_handler.write(command.encode('utf-8'))

    async def _collect_status(self):
        """
        Send all status collection commands in sequence
        """
        for command in self.status_commands:
            if not self._running:
                break
            await self._send_command(command)
            await asyncio.sleep(self.command_delay)

        self.current_cycle += 1
        if self.current_cycle >= self.rare_commands_every_n_cycles:
            self.current_cycle = 0
            for command in self.rare_status_commands:
                if not self._running:
                    break
                await self._send_command(command)
                await asyncio.sleep(self.command_delay)

    async def _run_loop(self):
        """
        Main loop that periodically collects status
        """
        self._running = True
        if self.logger:
            self.logger.printLn(f"StatusCollector: Started (interval={self.interval}s)")

        try:
            while self._running:
                await self._collect_status()
                # Wait for the interval before next cycle
                await asyncio.sleep(self.interval)
        except asyncio.CancelledError:
            if self.logger:
                self.logger.printLn("StatusCollector: Cancelled")
        except Exception as e:
            if self.logger:
                self.logger.printLn("StatusCollector: Error in run loop:", e)
            else:
                print(f"StatusCollector: Error in run loop: {e}")
        finally:
            self._running = False
            if self.logger:
                self.logger.printLn("StatusCollector: Stopped")

    def start(self):
        """
        Start the status collection background task
        """
        if self._running:
            if self.logger:
                self.logger.printLn("StatusCollector: Already running")
            return

        self._task = asyncio.create_task(self._run_loop())
        return self._task

    def stop(self):
        """
        Stop the status collection background task
        """
        if not self._running:
            return

        self._running = False
        if self._task:
            self._task.cancel()
