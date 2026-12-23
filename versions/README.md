# Resume versions by job type

One-page versions of my resume, each aimed at one type of job. The full two-page resume stays in the repository root.

| Job type  | English                                                | Portuguese                                             |
| --------- | ------------------------------------------------------ | ------------------------------------------------------ |
| C# / .NET | [`resume-dotnet-en.pdf`](dotnet/resume-dotnet-en.pdf)  | [`resume-dotnet-pt.pdf`](dotnet/resume-dotnet-pt.pdf)  |
| PHP       | [`resume-php-en.pdf`](php/resume-php-en.pdf)           | [`resume-php-pt.pdf`](php/resume-php-pt.pdf)           |

Narrower Portuguese versions:

- [`resume-dotnet-comex-pt.pdf`](dotnet/resume-dotnet-comex-pt.pdf): C#/.NET for foreign trade and logistics
- [`resume-dotnet-finance-pt.pdf`](dotnet/resume-dotnet-finance-pt.pdf): C#/.NET for finance
- [`resume-php-react-pt.pdf`](php/resume-php-react-pt.pdf): PHP with React

Narrower English version:

- [`resume-dotnet-modernization-en.pdf`](dotnet/resume-dotnet-modernization-en.pdf): maintaining and modernizing .NET and PHP systems

## Build

Run from the repository root, because the files share `custom-commands.tex` and `src/`:

```sh
pdflatex -output-directory=versions/dotnet versions/dotnet/resume-dotnet-en.tex
```

## Add a version for another type of job

1. Copy the closest folder and rename it, for example `versions/frontend/`.
2. Edit the summary, the order of the skills, the bullets and the projects.
3. Build it and check that it still fits on one page.

`shared/preamble.tex` holds the layout and the contact line. Education comes from `src/`, so a change there reaches every version. Other facts, such as numbers and dates, are written in each file: when one changes in the base resume, change it here too.
