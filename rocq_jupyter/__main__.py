from ipykernel.kernelapp import IPKernelApp
from .kernel import RocqKernel
IPKernelApp.launch_instance(kernel_class=RocqKernel)