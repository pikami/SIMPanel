import uasyncio as asyncio

class SimInitializer:
    """
    Handles the initialization sequence for the SIM module.
    Sends AT commands from config and waits for responses.
    """

    def __init__(self, uart_handler, config, module_status, command_delay=2.0, logger=None):
        """
        Initialize SimInitializer

        Args:
            uart_handler: UARTHandler instance to send commands to
            config: Config instance containing initialization commands
            logger: Optional logger instance for logging
        """
        self.uart_handler = uart_handler
        self.config = config
        self.module_status = module_status
        self.command_delay = command_delay
        self.logger = logger
        self._running = False
        self._task = None

    def start(self):
        """
        Start the initialization sequence.
        """
        if self._running:
            if self.logger:
                self.logger.printLn("SimInitializer: Already running")
            return

        self._task = asyncio.create_task(self._run_task())

        return self._task

    async def _run_task(self):
        self._running = True
        try:
            await self._initialize()
        except asyncio.CancelledError:
            if self.logger:
                self.logger.printLn("SimInitializer: Cancelled")
        except Exception as e:
            if self.logger:
                self.logger.printLn("SimInitializer: Error in run task:", e)
            else:
                print(f"SimInitializer: Error in run task: {e}")
        finally:
            self._running = False
            if self.logger:
                self.logger.printLn("SimInitializer: Stopped")
            self._task = None

    async def _initialize(self):
        """
        Execute the initialization commands from the config.
        """
        
        # Wait for operator_mode to be set
        self.logger.printLn("SimInitializer: Waiting for operator mode to be set...")
        while self.module_status.operator_mode == None:
            await asyncio.sleep(1)
        self.logger.printLn("SimInitializer: Operator mode is set, continuing...")

        # Execute initialization commands
        init_commands = self.config.get_init_commands()
        for command in (init_commands or []) :
            self.logger.printLn("SimInitializer: Sending init command:", command)
            self.uart_handler.write((command + '\r\n').encode('utf-8'))
            await asyncio.sleep(self.command_delay)

        self.logger.printLn("SimInitializer: Initialization sequence completed.")
