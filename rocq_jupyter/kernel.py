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

    def process_output(self, output):
        if not self.silent:
            stream_content = {'name': 'stdout', 'text': extract_contents(output)}
            self.send_response(self.iopub_socket, 'stream', stream_content)

    def read_rocq_output(self, prompt="Rocq < "):
        output = ""
        while not output.endswith(prompt):
            char = self.rocqwrapper.stdout.read(1)
            if char == "":
                raise RuntimeError("Rocq process terminated unexpectedly:\n" + output)
            output += char
        return output[:-len(prompt)]
        # return output

    def do_execute(self, code, silent, store_history=True,
                   user_expressions=None, allow_stdin=False):
        self.silent = silent
        self.rocqwrapper.stdin.write(code + "\n") 
        self.rocqwrapper.stdin.flush()
        # TODO: implement proper response collection.
        output = self.read_rocq_output()
        if not silent:
            stream_content = {'name': 'stdout', 'text': extract_contents(output)}
            self.send_response(self.iopub_socket, 'stream', stream_content)
        return {'status': 'ok', 'execution_count': self.execution_count,
                'payload': [], 'user_expressions': {}}