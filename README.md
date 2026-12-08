# rocq_jupyter
A jupyter kernel for the Rocq proof assistant

# rocq_jupyter
### version 0.0.1

A Jupyter kernel for the [Rocq proof assistant](https://rocq-prover.org/) (formerly Coq).

## Installation

```bash
git clone https://github.com/wgibbs-rs/rocq_jupyter.git
cd rocq_jupyter
pip install "."
python -m rocq_jupyter.install
```

## Limitations

rocq_jupyter is currently in the early stages of development. While it works for most
Rocq cases, it does not support running cells out of order. Contributions to fix
bugs or implement new features are welcome.

rocq_jupyter has been developed with Python 3.14.7 and Rocq 9.0.0, and might fail
(more frequently) on other versions of these tools.