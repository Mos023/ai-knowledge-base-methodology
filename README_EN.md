# AI-Friendly Enterprise Knowledge Base Methodology

> A methodology, tools, and scaffolding framework for making AI agents work reliably in enterprise knowledge bases—without fabrication, with traceability, and continuous auditability.
>
> Distilled from a real procurement supply chain project and published open-source with all sensitive details anonymized.

## What Problem Does This Solve?

When teams introduce AI assistants (Claude / GPT / custom agents) to work with enterprise knowledge bases, they typically encounter four categories of problems:

1. **AI Fabrication**: AI fills content based on "reasonable speculation," causing seemingly professional but unsourced content to appear in the knowledge base
2. **Multi-Contributor Chaos**: When merging knowledge bases maintained by multiple people, the source of each piece of content cannot be traced, making conflict resolution impossible
3. **Low AI Retrieval Efficiency**: Knowledge bases written from a human perspective are hard for AI to find, locate precisely, or retrieve completely
4. **Business-Technical Disconnect**: Business documents and technical design documents are maintained separately; changing one often forgets to update the other

The core principle of this methodology is: **design the knowledge base as "executable context for AI"**, not just documentation for human readers.

## Core Philosophy

```
Business Knowledge Layer (WHY)    ←→    System Design Layer (HOW)
   Business rules                       Fields / State machines / APIs
   Business roles                       Permissions / Interactions
   Business processes                   Data models
        ↓                                      ↓
        └──── Both layers must be consistent ─────┘
                    ↓
            AI is the only faithful reader
                    ↓
         Five-dimension review committee continuously audits
```

## Directory Guide

| Directory | Content | Suitable For |
|-----------|---------|--------------|
| `01-Core-Methodology/` | Two-layer architecture, no-fabrication principle, multi-contributor collaboration, knowledge boundaries | **Must-read for all contributors** |
| `02-Review-System/` | Five-dimension review committee design, review workflows | Knowledge base administrators |
| `03-Toolset/` | Audit scripts, frontmatter repair, module scaffolding | Knowledge base administrators |
| `04-Onboarding/` | 30-minute quick start, first module, common pitfalls | New contributors |
| `05-Case-Study/` | Anonymized real-world evolution case | Those who want deeper understanding |
| `06-Scaffold-Templates/` | Directly forkable knowledge base directory structure and templates | Those who want to use it immediately |

## Quick Start (30 Minutes)

```bash
# 1. Copy the scaffold
cp -r 06-Scaffold-Templates/ my-knowledge-base/

# 2. Enter your knowledge base
cd my-knowledge-base/

# 3. Create the first module
python ../03-Toolset/scaffold_module.py --module "01-User-Management" --domain "my-platform"

# 4. Run the audit
python ../03-Toolset/kb_audit.py --kb-root .
```

See `04-Onboarding/01-Quick-Start.md` for detailed steps.

## Three Iron Rules of the Methodology

1. **Search Knowledge Base First**: Before executing any task, AI must first search the knowledge base. If not found, ask people. **Never speculate**.
2. **No Fabrication**: Every piece of content in the knowledge base must have a source (institutional documents / code analysis / business confirmation). Content without sources must be marked as PENDING.
3. **Two-Layer Synchronization**: When modifying business rules, you must synchronously check the system design layer, and vice versa.

## Why This Methodology Works

This methodology comes from a real procurement supply chain project (10+ business modules, 5+ contributors, 400+ documents), refined over 6 months of evolution. Its effectiveness is demonstrated by:

- **Significantly improved AI answer accuracy** (because all rules have clear sources and structured expressions)
- **Greatly reduced multi-contributor merge conflicts** (source markers + item-by-item confirmation + PENDING mechanism)
- **New member onboarding time reduced from 1 week to 1 day** (onboarding guides + scaffolding + unified standards)
- **Automated detailed design document generation from knowledge base reaches 70%** (structured knowledge → template filling)

## Contributing

Welcome Issues and PRs. Especially welcomed:

- Your experience and lessons learned from applying this methodology in your own projects
- Additions and improvements to the Five-Dimension Review Committee roles
- Feature enhancements for audit scripts
- Clarifications and additions to onboarding guides

## License

MIT

## Copyright

Copyright (c) 2026 Mos023.cheng

Author: Mos023.cheng
Email: vipqk233@qq.com

---

*中文版请参见 [README.md](README.md)*
