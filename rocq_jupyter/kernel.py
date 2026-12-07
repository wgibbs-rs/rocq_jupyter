from ipykernel.kernelbase import Kernel
from pexpect import replwrap, EOF
import pexpect

import subprocess
from subprocess import check_output
import os.path
import uuid
import random
import string

import re
import signal

__version__ = '0.0.1'

version_pat = re.compile(r'version (\d+(\.\d+)+)')

from .display import extract_contents

class IREPLWrapper(replwrap.REPLWrapper):
    """A subclass of REPLWrapper that gives incremental output
    specifically for rocq_jupyter.

    The parameters are the same as for REPLWrapper, except for one
    extra parameter:

    :param line_output_callback: a callback method to receive each batch
      of incremental output. It takes one string parameter.
    """
    def __init__(self, cmd_or_spawn, orig_prompt, prompt_change, unique_prompt,
                 extra_init_cmd=None, line_output_callback=None):
        self.unique_prompt = unique_prompt
        self.line_output_callback = line_output_callback
        self.ps1_re = r"(\(\w+\) )?" + re.escape(self.unique_prompt + ">")
        self.ps2_re = re.escape(self.unique_prompt + "+")
        replwrap.REPLWrapper.__init__(self, cmd_or_spawn, orig_prompt,
                prompt_change, new_prompt=self.ps1_re,
                continuation_prompt=self.ps2_re, extra_init_cmd=extra_init_cmd)

    def _expect_prompt(self, timeout=-1):
        prompts = [self.ps1_re, self.ps2_re]
        if timeout == None:
            prompts.extend(['\r?\n', '\r'])
            while True:
                pos = self.child.expect_list([re.compile(x) for x in prompts], timeout=None)
                if pos == 2:
                    self.line_output_callback(self.child.before + '\n')
                elif pos == 3:
                    self.line_output_callback(self.child.before + '\r')
                else:
                    if len(self.child.before) != 0:
                        self.line_output_callback(self.child.before)
                    break
        else:
            pos = self.child.expect_list([re.compile(x) for x in prompts], timeout=timeout)
        return pos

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
            self._banner = check_output(['rocq', '--version']).decode('utf-8')
        return self._banner

    language_info = {
        "name": "rocq",
        "mimetype": "text/x-coq",
        "file_extension": ".v",
    }

    def __init__(self, **kwargs):
        # Make a random prompt, further reducing chances of accidental matches.
        self.unique_prompt = "PROMPT_" + ''.join(random.choices(string.ascii_uppercase, k=12))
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