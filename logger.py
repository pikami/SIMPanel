import os
import time

class Logger:
    def __init__(self, base_path, max_lines=1000, max_files=5, auto_flush=True):
        """
        base_path : str : base path of the log file (without number)
        max_lines : int : max lines per file before rotating
        max_files : int : number of rotated files to keep
        auto_flush : bool : flush + sync after each write
        """
        self.base_path = base_path
        self.max_lines = max_lines
        self.max_files = max_files
        self.auto_flush = auto_flush

        self.current_file_index = 1
        self.current_line_count = 0
        self._open_file()

    def _log_filename(self, index):
        return "{}_{}.txt".format(self.base_path, index)

    def _open_file(self):
        # Find the first available index to append
        dir_path = self.base_path.rsplit('/', 1)[0]
        if not dir_path:
            dir_path = '/'
        
        for i in range(1, self.max_files+1):
            fname = self._log_filename(i)
            # Check if the file basename exists in the directory listing
            if fname.rsplit('/', 1)[-1] not in os.listdir(dir_path):
                self.current_file_index = i
                self.current_line_count = 0
                break
        self._file = open(self._log_filename(self.current_file_index), 'a')

        # Count existing lines in file
        try:
            with open(self._log_filename(self.current_file_index), 'r') as f:
                self.current_line_count = sum(1 for _ in f)
        except:
            self.current_line_count = 0

    def _rotate(self):
        # Close current file safely
        if self._file:
            self._file.flush()
            os.sync()
            self._file.close()

        # Increment index
        self.current_file_index += 1
        if self.current_file_index > self.max_files:
            self.current_file_index = 1

        # Overwrite old file
        self._file = open(self._log_filename(self.current_file_index), 'w')
        self.current_line_count = 0

    def printLn(self, *args):
        """Append a line of text to the log"""
        msg = " ".join(map(str, args))
        print(msg) # Also print to REPL
        try:
            self._file.write(str(msg) + '\n')
            self.current_line_count += 1
            if self.current_line_count >= self.max_lines:
                self._rotate()
            elif self.auto_flush:
                self._file.flush()
                os.sync()
        except Exception as e:
            print("Logging error:", e)
            self._reopen_file()

    def printF(self, fmt, *args, **kwargs):
        """Append a formatted line to the log (like printf)"""
        line = fmt.format(*args, **kwargs)
        self.printLn(line) # printLn will also print to REPL

    def _reopen_file(self):
        try:
            if self._file:
                self._file.close()
        except:
            pass
        time.sleep(0.01)
        self._open_file()

    def close(self):
        """Close the log file safely"""
        try:
            if self._file:
                self._file.flush()
                os.sync()
                self._file.close()
        except Exception as e:
            print("Error closing log file:", e)
        self._file = None
