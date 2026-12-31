# AI citation checker

People now ask ChatGPT, Claude and Perplexity the questions they used to type into Google. This tells you whether those answers send people to you or to your competitor.

Give it your business name, your website and the questions your customers ask. It asks each AI engine with web search switched on, reads the sources behind every answer, and reports:

- how often your site is cited, and how often you are only named
- which sites are cited instead of you, question by question
- which engine knows you and which does not

## See it without an API key

Needs Python 3.10 or newer. Nothing to install.

```
git clone https://github.com/digitalshivraj/ai-citation-checker
cd ai-citation-checker
python3 -m citecheck --name "Northgate Dental" --domain northgate-dental.example --answers examples/answers.json
```

The repository ships eight saved answers for a made-up dental practice in Leeds. They are sample data, not real AI output. This is the report they produce:

```
# AI citation check: Northgate Dental

- Answers checked: 7
- Cited your site (northgate-dental.example): **3 of 7 (43%)**
- Named you in the text: 4 of 7 (57%)
- Calls that failed and are not counted: 1

## By question

| Question | Engine | Result | Cited instead |
|---|---|---|---|
| best dentist in Leeds for nervous patients | perplexity | cited, source #3 | brightsmile-leeds.example, citydental-leeds.example |
| best dentist in Leeds for nervous patients | openai | absent | brightsmile-leeds.example, citydental-leeds.example |
| emergency dentist Leeds open on Sunday | perplexity | absent | citydental-leeds.example, nhs.uk |
| emergency dentist Leeds open on Sunday | openai | cited, source #2 | citydental-leeds.example |
| ...

## Who gets cited instead

| Site | Answers that cite it |
|---|---|
| citydental-leeds.example | 4 |
| brightsmile-leeds.example | 3 |
```

## Run it on your business

1. Write your customers' questions in a text file, one per line, the way a customer would ask them. See `examples/questions.txt`.
2. Set the API key of at least one engine. Any one is enough.

```
export PERPLEXITY_API_KEY=...
export OPENAI_API_KEY=...
export ANTHROPIC_API_KEY=...
```

3. Run it.

```
python3 -m citecheck --name "Your Business" --domain yourbusiness.com \
  --questions questions.txt --save answers.json --report report.md
```

| Option | What it does |
|---|---|
| `--name` | Your business name as people write it. Repeat it for other spellings. |
| `--domain` | Your website. Repeat it if you have more than one. Subdomains are included. |
| `--engines perplexity,openai` | Use only these engines. Default: every engine whose key is set. |
| `--runs 3` | Ask each question three times. Answers change from run to run. |
| `--save answers.json` | Keep the raw answers, so the report can be rebuilt later with `--answers`. |
| `--report report.md` | Write the report to a file instead of the screen. |

To use a different model, set `PERPLEXITY_MODEL`, `OPENAI_MODEL` or `ANTHROPIC_MODEL`.

## How it decides

- **Cited**: one of your domains, or a subdomain of it, is among the sources the engine used, or is written in the answer itself.
- **Named**: your business name appears in the answer as a whole word.
- **Cited instead**: every other site in the sources. Places where anyone can post, such as Reddit, YouTube and Yelp, are kept out of this list.
- **A failed call is listed as failed.** It is never counted as "absent".

## Limits

- One run is a sample. Use `--runs` and repeat the check every week or month to see a trend.
- An answer from the API is not always what a person sees in the app, where location and history can change it.
- Every question costs one API call per engine per run.
- The engine connectors follow each provider's API reference as of December 2026 and are tested against responses in the documented shape. If a provider changes its API, the report shows the error text it returned.

Run the tests with `python3 -m unittest discover -s tests`.

## Work with me

I build search and AI visibility systems for businesses: site audits, content that AI engines can cite, local listings, and a dashboard that shows the work and the result.

If people ask AI for what you sell and the answer names your competitor, write to me at
[chincholkar.shivraj1@gmail.com](mailto:chincholkar.shivraj1@gmail.com). More of
my work is on my [GitHub profile](https://github.com/digitalshivraj).
