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

## User interface

Every screen and interaction follows two sets of principles.

Nielsen's ten usability heuristics
(https://www.nngroup.com/articles/ten-usability-heuristics/):

1. Visibility of system status
2. Match between the system and the real world
3. User control and freedom
4. Consistency and standards
5. Error prevention
6. Recognition rather than recall
7. Flexibility and efficiency of use
8. Aesthetic and minimalist design
9. Help users recognise, diagnose and recover from errors
10. Help and documentation

Don Norman's six design principles
(https://www.heurio.co/don-norman-principles-of-design): visibility,
feedback, affordance, mapping, constraints and consistency.

When proposing or reviewing UI work, name the principles a design decision
serves or breaks.

### Accessibility

The interface conforms to the Web Content Accessibility Guidelines (WCAG) 2.2
at level AA (https://www.w3.org/TR/WCAG22/). Its four principles are that
content is perceivable, operable, understandable and robust.

The full text of the specification is saved in the repository as
`wcag_2point2`. Look criteria up there by number or name during UI work, and
do not rely on memory.

Criteria that matter most for this application:

- **Keyboard (2.1.1) and visible focus (2.4.7, 2.4.11):** recording, import,
  playback and chat all work without a mouse, and the focused control is
  always visible.
- **Contrast (1.4.3) and use of colour (1.4.1):** text has a contrast ratio of
  at least 4.5:1, and state such as "recording" is never shown by colour
  alone.
- **Status messages (4.1.3):** progress of transcription and summarising, and
  new chat answers, are announced to screen readers.
- **Target size (2.5.8):** controls are at least 24 by 24 CSS pixels.
- **Labels and errors (3.3.1, 3.3.2):** every input has a label, and errors
  say what went wrong and how to fix it.
- **Resize and reflow (1.4.4, 1.4.10):** the layout works at 200% text size
  and in a narrow window.
- **Text alternatives (1.1.1):** icons and buttons without text have an
  accessible name.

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
