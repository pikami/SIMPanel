class Config:
    """
    Configuration class for the SIMPanel
    """

    def __init__(self):
        self.config = {}
        self.init_commands = []

    def load(self):
        """
        Load the configuration from the file
        """
        with open(".env", "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    key, value = line.split("=", 1)
                    self.config[key] = value

        self.init_commands = [
            value for key, value in sorted(self.config.items())
            if key.startswith("INIT_CMD_")
        ]

    def get(self, key):
        """
        Get a configuration value
        """
        return self.config.get(key)

    def getInt(self, key, default=None):
        """
        Get a configuration value as int
        """
        value = self.get(key)
        if value is not None:
            return int(value)
        return default

    def getFloat(self, key, default=None):
        """
        Get a configuration value as float
        """
        value = self.get(key)
        if value is not None:
            return float(value)
        return default

    def get_init_commands(self):
        """
        Get the initialization commands
        """
        return self.init_commands
