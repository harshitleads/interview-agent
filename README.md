# LLM Evals for Decision-Making

An AI-powered PM interview coaching CLI tool that uses local LLMs via Ollama to evaluate structured thinking and decision-making frameworks.

---

## What It Does

This tool presents PM interview scenarios in the terminal and evaluates responses against structured rubrics — testing skills like prioritization, tradeoff analysis, and product sense. Built to explore how LLMs can serve as evaluators for open-ended decision-making tasks, not just answer generators.

- Python-based CLI, runs entirely locally via Ollama
- Logs user responses and scores to CSV for progress tracking
- Early exploration of the LLM-as-judge pattern for PM interview prep
- Predecessor to [PM Salary Ace](https://pm-salary-quest.lovable.app), which productized these concepts into a full web app

## Stack

- **Runtime:** Python
- **LLM backend:** Ollama (local inference)
- **Logging:** CSV via Google Sheets integration

## Context

Built to validate whether LLMs could reliably evaluate structured PM responses. Key learning: AI-generated rubrics needed human review to catch overly generous scoring and edge cases. That reliability constraint directly shaped the design decisions in PM Salary Ace.

---

*For the production version, see [PM Salary Ace](https://pm-salary-quest.lovable.app) | [Portfolio write-up](https://harshit.ai/work/pm-salary-ace)*

---

Built by [Harshit Sharma](https://harshit.ai).
