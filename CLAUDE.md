# Conventions for this repository

These rules apply to all code and commits, whether written by hand or with an
AI assistant.

## Python

The test for all of these is whether the code is easy to understand.

- **Layout:** use whitespace to separate logical blocks.
- **Names:** variables, constants, functions, classes and methods describe what
  they represent. No Hungarian notation.
- **Docstrings:** every class, method and function has one. It summarises the
  purpose and describes parameters and return values.
- **Inline comments:** each significant block in a long or complex function
  gets a comment explaining its logic. Short functions should be clear from
  the code and docstring alone.
- **No duplicated logic:** code used more than once becomes a function or
  method.
- **Control structures:** keep loops and conditionals simple and clear.
- **Model View Controller:** view and control logic are separate from the
  model. The controller holds model information and passes it to the view.
- **Abstraction:** public interfaces of classes are simple and reusable.
- **Encapsulation:** a method only accesses the state of its own object and
  never updates the state of another object directly.
- **Inheritance:** subclasses extend their superclass without re-implementing
  or breaking its behaviour. Abstract classes group shared behaviour.

## C++ and Rust

- C++ follows the Google C++ Style Guide:
  https://google.github.io/styleguide/cppguide.html
- Rust follows the Rust Style Guide:
  https://doc.rust-lang.org/style-guide/

## Commits

- **Atomic:** one change per commit. Do not mix a bug fix with a feature.
- **Say what and why, not how.** The diff already shows how. There is no need
  to list changed files; function and type names are fine.
- **Active voice, present tense.** The subject completes the sentence
  "If applied, this commit will ...".
- **Add a body when the subject is not enough,** describing the effect of the
  change.

Example:

```
Add support for loading settings

Adds a new function load_settings() called from main() that extracts
settings from the command line arguments.
```
