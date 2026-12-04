# Conventions for this repository

These rules apply to all code and commits, whether written by hand or with an
AI assistant.

## Python

All Python code follows PEP 8 (https://peps.python.org/pep-0008/) and all
docstrings follow PEP 257 (https://peps.python.org/pep-0257/). The full text
of both is saved in the repository as `docs/references/pep-8.txt` and
`docs/references/pep-257.txt`. Look rules up there, and do not rely on
memory.

Points from the two PEPs that are easiest to get wrong:

- **Line length:** code lines are at most 79 characters; comments and
  docstrings at most 72.
- **Naming:** `lower_case_with_underscores` for functions, methods and
  variables, `CapWords` for classes, `UPPER_CASE` for constants.
- **Imports:** at the top of the file, one per line, grouped as standard
  library, third party, then local, with a blank line between groups.
- **Docstring summary:** one line, written as a command ("Return the ...",
  not "Returns the ..."), ending in a full stop.
- **Multi-line docstrings:** summary line, blank line, then details, with the
  closing quotes on a line of their own. Arguments are listed one per line.
- **Comparisons:** `is` and `is not` for `None`; no `== True`.
- **Exceptions:** catch specific exceptions, never a bare `except:`.

The rules below come on top of the PEPs. Where they are stricter, they take
precedence, as PEP 8 allows for project-specific guides. The test for all of
them is whether the code is easy to understand.

- **Layout:** use whitespace to separate logical blocks.
- **Names:** variables, constants, functions, classes and methods describe what
  they represent. No Hungarian notation.
- **Docstrings:** every class, method and function has one, including
  non-public ones, which is stricter than PEP 8. It summarises the purpose
  and describes parameters and return values.
- **Type hints:** every function and method has type hints on all
  parameters and on the return value, including `-> None`. Formatting
  follows PEP 8: `name: str = "default"` and spaces around `->`.
- **Comments inside functions:** each significant block in a long or complex
  function gets a comment on its own line above the block, explaining its
  logic. Short functions should be clear from the code and docstring alone.
  Comments on the same line as a statement are used sparingly, as PEP 8
  asks.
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

## Testing

Tests are written with pytest and live in a `tests/` folder next to the code
they test, in files named `test_*.py`. All tests pass before a commit.

### Choosing test cases

For every function, go through the ZOMBIES list and write a test for each
item that applies:

- **Zero:** empty input, such as an empty string, list or file, and `None`
  where it is allowed.
- **One:** exactly one item.
- **Many:** several items, including duplicates.
- **Boundaries:** the smallest and largest valid values, and the values just
  outside them. For numbers this includes zero and negative numbers.
- **Interfaces:** the function is called the way real callers will call it,
  including optional arguments left out.
- **Exceptions:** invalid input raises the documented exception with a clear
  message.
- **Simple:** start with the simplest case and add one behaviour at a time.

Edge cases specific to this application:

- An empty transcript, and a transcript with a single segment.
- A segment with no speaker name or no text.
- Timestamps that are out of order, overlapping, negative or missing.
- Text with umlauts and other non-ASCII characters.
- A file in an unexpected encoding or an unsupported format.
- A question that has no relevant passage in the meeting.

### Writing tests

- **Test behaviour, not implementation.** Call the public interface and check
  the result. A test should not need to change when the code is refactored
  without changing what it does.
- **One behaviour per test.** The test name says what is being tested and
  what should happen, for example
  `test_import_empty_file_returns_no_segments`.
- **Arrange, act, assert.** Set up the input, make one call, check the
  outcome, in that order and visibly separated.
- **No logic in tests.** No loops or conditionals. Use
  `pytest.mark.parametrize` to run one test over a list of cases.
- **Deterministic.** No network access, no real language model, no
  dependence on the current time or on random values. Use small fakes for
  these.
- **Clear failures.** When a test fails, the message shows what was expected
  and what was returned.
- **A bug gets a test first.** Reproduce a bug with a failing test before
  fixing it.

Test functions follow the same style rules as other code, including a
docstring and type hints.

### What unit tests do not cover

Output from the language model varies, so it is never checked by exact text
in a unit test. Unit tests cover the deterministic parts (import, chunking,
retrieval ranking) with a fake model. The quality of summaries and answers
is measured separately with the evaluation question set.

### Sources

These rules are a paraphrase. The sources are linked and not copied into the
repository, because their licences do not allow it or the content changes
with each release.

- James Grenning, "TDD Guided by ZOMBIES":
  https://blog.wingman-sw.com/tdd-guided-by-zombies
- Software Engineering at Google, chapter 12 "Unit Testing":
  https://abseil.io/resources/swe-book/html/ch12.html
- pytest documentation, parametrised tests:
  https://docs.pytest.org/en/stable/how-to/parametrize.html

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
`docs/references/wcag-2.2.txt`. Look criteria up there by number or name
during UI work, and do not rely on memory.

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
