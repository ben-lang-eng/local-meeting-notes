# Development environment

This project is developed inside an Ubuntu Linux virtual machine (VM) running
under Hyper-V on a Windows 11 laptop, and not directly on Windows. This
document explains why, and what that choice costs.

## Why a virtual machine

Installing a dependency runs code from the internet. In 2026, official
releases of widely used packages were compromised and distributed through the
normal package repositories: LiteLLM on PyPI and Axios on npm. In both cases,
installing the affected version was enough to run malicious code on the
developer's machine, with no mistake in the developer's own code.

A VM limits the damage. If a compromised package runs inside the VM, it
reaches what is inside the VM, and not the browser sessions, saved passwords
and personal files on the host. If something looks wrong, the VM can be
disconnected, deleted and rebuilt from a clean image.

This reasoning, and the practices below, follow a security advisory written
for students by Lorna McDonald of The University of Queensland
(https://about.uq.edu.au/experts/1071). The text here is a paraphrase;
credit for the guidance goes to her.

## Practices adopted from the advisory

| Practice | Status in this project |
|---|---|
| Develop inside a VM | Done. All installs and code execution so far happen in the VM. |
| Pin exact dependency versions | Planned. No dependencies are installed yet; a lockfile will be committed with the first one. |
| Wait before using newly published releases | Applied to Ollama: a six-day-old release was installed instead of one published the same day. For Python packages, to be set up with the first dependency. |
| Treat every install as running untrusted code | Adopted as a rule for this project. |
| Keep credentials out of the VM | Partly. See the limits below. |

## What the VM costs this project

The application targets Windows, so developing on Linux has consequences:

- **Audio capture cannot be tested in the VM.** Capturing system sound uses a
  Windows interface (WASAPI), which only exists on the host.
- **Performance figures from the VM are not valid.** The VM has a share of the
  processor and memory and no graphics card. Timings for transcription and
  the language model must be measured on Windows itself.

A tool that must be measured on real hardware cannot be developed in complete
isolation. The workflow below accepts one deliberate, limited exposure of the
host instead of ongoing development on it.

## Two-step workflow

1. **Develop and test in the Ubuntu VM.** Everything that does not depend on
   the operating system is built here: transcript import, chunking,
   retrieval, summarising and the web interface. All day-to-day installs and
   code execution happen in the VM.
2. **Run natively on Windows at milestones only.** The code is cloned from
   GitHub onto the host to measure timings and to test audio capture. This
   is not used for day-to-day work.

The VM and the host do not talk to each other over the network. Code moves
between them only through the GitHub repository.

Running on Windows means installing the dependencies there, which is the risk
the VM is meant to avoid. Four rules keep that risk small:

- Install only from the lockfile, with exact versions and hashes.
- Use only versions that have already been installed and run in the VM.
- Avoid releases that are only a few days old.
- Keep the list of dependencies short.

Packaging the application as an executable would not change this. An
executable contains the same libraries and runs them with the same rights,
and a Windows executable has to be built on Windows in any case.

This split matches the design, where the Windows-specific parts sit behind
small interfaces.

## Limits and open points

- **The VM is not free of credentials.** It holds a GitHub login used to push
  this repository, and the login for the AI coding assistant. A compromised
  package could reach both. A token restricted to this one repository would
  reduce that risk and has not been set up yet.
- **Models run inside the VM, on the processor.** The VM's memory limit was
  raised to 10 GB and Ollama is installed in it, so development needs no
  connection to the host. Letting the VM call Ollama on the host was
  considered and rejected, because it would open a network path between
  the two. Speeds measured in the VM are not valid for the target laptop.
- **A VM is not a guarantee.** It reduces what an attacker can reach; it does
  not replace pinned versions and care about what gets installed.

## Further reading

Sources cited by the advisory:

- PyPI incident report on the LiteLLM compromise:
  https://blog.pypi.org/posts/2026-04-02-incident-report-litellm-telnyx-supply-chain-attack/
- Microsoft on the Axios npm compromise:
  https://www.microsoft.com/en-us/security/blog/2026/04/01/mitigating-the-axios-npm-supply-chain-compromise/
