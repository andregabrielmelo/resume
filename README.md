# André Melo, resume

LaTeX source for my resume in two languages. Both share `custom-commands.tex`.

| Language   | Main file       | Sections     | PDF             |
| ---------- | --------------- | ------------ | --------------- |
| English    | `resume-en.tex` | `src/en/`    | `resume-en.pdf` |
| Portuguese | `resume-pt.tex` | `src/pt/`    | `resume-pt.pdf` |

Build locally with `pdflatex resume-en.tex` and `pdflatex resume-pt.tex`. In Overleaf, pick the main document under Menu > Main document.

One-page versions for specific types of jobs (C#/.NET and PHP) are in [`versions/`](versions/README.md).

## Job search pipeline

[`.claude/skills/job-search`](.claude/skills/job-search/SKILL.md) is a Claude skill that searches for jobs, tailors a resume per company into `companies/<company>/` and tracks the applications. In a Claude session with this repository, ask for "a job search round". Its profile and job queue are private and stay outside this repository.

## Known issue: contact-line icons and ATS parsers

The phone, email, website, LinkedIn and GitHub icons in the heading come from `fontawesome5`. `\seticon` in `custom-commands.tex` wraps each one in an empty `ActualText`, so most PDF text extractors skip it. Some applicant tracking systems (ATS) ignore `ActualText`, though. They may read the icons as stray symbols, or misparse the contact line, so the phone number or email lands in the wrong field.

If an ATS shows a garbled contact line, swap the icons for plain-text separators such as `\enspace|\enspace` in `src/en/heading.tex` and `src/pt/heading.tex`. Then drop `\seticon` and the `fontawesome5` and `accsupp` packages.
