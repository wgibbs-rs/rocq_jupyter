from ipykernel.kernelbase import Kernel

import subprocess
import re

__version__ = '0.0.1'

version_pat = re.compile(r'version (\d+(\.\d+)+)')

from .display import extract_contents

class RocqKernel(Kernel):
    implementation = 'rocq_jupyter'
    implementation_version = __version__

    @property
    def language_version(self):
        m = version_pat.search(self.banner)
        return m.group(1)

    _banner = None

    @property
    def banner(self):
        if self._banner is None:
            self._banner = subprocess.check_output(['rocq', '--version']).decode('utf-8')
        return self._banner

    language_info = {
        "name": "rocq",
        "mimetype": "text/x-coq",
        "file_extension": ".v",
    }

    def __init__(self, **kwargs):
        Kernel.__init__(self, **kwargs)
        self._start_rocq()
        self._known_display_ids = set()

    def _start_rocq(self):
        self.rocqwrapper = subprocess.Popen(
            ["rocq", "top"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        # Consume welcome message and initial prompt
        self.read_rocq_output()

    def format_commands(self, code: str) -> List[str]:
        # Skip any empty inputs
        if code == "": return []
        # commands = []
        # Rocq is line insensitive, so we'll simply remove them for simplicity.
        # Each '.' is the end of a new command.
        formatted = code.replace("\n", " ").strip()
        # Only the internal kernel can shut down Rocq, so we'll remove any
        # attempts at shutting down Rocq.
        formatted = re.sub(r"\bQuit\s*\.", "", formatted)
        # As "Back _." is only available in the Rocq REPL, we'll remove this as well.
        formatted = re.sub(r"\bBack\b[^.]*\.", "", formatted)
        # Similarly, remove BackTo and Reset for now.
        formatted = re.sub(r"\bBackTo\b[^.]*\.", "", formatted)
        formatted = re.sub(r"\bReset\s*\.", "", formatted)
        # We'll split every command including the period (and not necessarily ending with one)
        commands = [cmd.strip() + "." for cmd in formatted.split(".") if cmd.strip()]
        if not code.endswith("."):
            commands[-1] = commands[-1][:-1]
        return commands

    # Process the output, and determine if any errors are detected. If any
    # errors are present, return false, and the error message.
    def process_output(self, output):
        if not self.silent:
            stream_content = {'name': 'stdout', 'text': extract_contents(output)}
            self.send_response(self.iopub_socket, 'stream', stream_content)
        return {'status': 'ok', 'execution_count': self.execution_count,
                'payload': [], 'user_expressions': {}}
        # return {'status': 'error', 'execution_count': self.execution_count,
        #         'ename': 'RocqError', 'evalue': msg, 'traceback': [msg]}

    def read_rocq_output(self, prompt="Rocq < "):
        output = ""
        while not output.endswith(prompt):
            char = self.rocqwrapper.stdout.read(1)
            if char == "":
                raise RuntimeError("Rocq process terminated unexpectedly:\n" + output)
            output += char
        return output[:-len(prompt)]

    def do_execute(self, code, silent, store_history=True,
                   user_expressions=None, allow_stdin=False):
        self.silent = silent
        commands = self.format_commands(code)
        result = {'status': 'ok', 'execution_count': self.execution_count,
                  'payload': [], 'user_expressions': {}}
        for c in commands:
            self.rocqwrapper.stdin.write(c + "\n") 
            self.rocqwrapper.stdin.flush()
            # TODO: implement proper response collection.
            result = self.process_output(self.read_rocq_output())
            if result['status'] != 'ok': break
        return result