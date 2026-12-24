# Topic-Based Curriculum Architecture

**Status:** Adopted design for the chapter-directory migration  
**Scope:** All maintained chapters under `book/`

## 1. Core model

The curriculum is organized by learning concepts, not by a fixed chapter template.

- **Stage:** A broad phase of the learner journey.
- **Chapter:** A curriculum container with a stable number and subject.
- **Topic:** A coherent subject area within a chapter.
- **Concept / lesson:** A focused learning unit that teaches one or a small set of closely related learning outcomes.
- **Part:** A subdivision of a concept only when the concept genuinely needs multiple lessons.

A chapter directory is a navigation and grouping boundary. It is not a requirement that every chapter contain the same number of topics, files, or sections.

## 2. Directory and filename conventions

New and migrated chapters use this general shape:

```text
book/
└── 03-sql-and-database-design/
    ├── README.md
    ├── relational-modeling/
    │   ├── 01-relational-model.md
    │   ├── 02-keys-and-constraints.md
    │   └── 03-normalization.md
    ├── sql-fundamentals/
    │   ├── 01-select-and-filtering.md
    │   └── 02-joins-and-aggregation.md
    └── projects/
        └── ecommerce-database-design.md
```

Rules:

1. Use lowercase kebab-case for directories and filenames.
2. Use descriptive names that identify the actual concept. Do not use generic filenames such as `simple-explanation.md` in every topic directory.
3. Use numeric prefixes only where they communicate a meaningful reading order. They are not required for every file.
4. Use `README.md` as the chapter landing page and topic index.
5. Create a topic subdirectory when it contains multiple related lessons or supporting material. A single focused lesson can live directly under the chapter directory.
6. Use `parts/` only when a single concept is too large for one coherent lesson. Prefer meaningful part names.
7. Put exercises and solutions in separate files only when their length, number, or spoiler risk makes separation useful.
8. Keep assets, SQL scripts, datasets, and runnable labs in clearly named supporting directories when they are substantial.

## 3. Flexible lesson composition

There is no mandatory section checklist. Authors select sections based on the learning objective, learner level, technical depth, and practical value.

Potential sections include:

- Learning objectives
- Prerequisites
- Simple explanation
- Real-world analogy
- Why it exists / problem it solves
- How it works internally
- Practical implementation
- Production use cases and trade-offs
- When to use it / when not to use it
- Common mistakes and debugging
- Security considerations
- Hands-on exercises
- Hint ladder and full solution
- Active recall questions
- Flashcards
- Further learning resources

Use a section when it materially improves understanding, implementation, judgment, or retention. Omit it when it would be repetitive, artificial, irrelevant, or disproportionate. Explain the limits of an analogy when the analogy could mislead.

Every lesson must still have a clear title, a defined learning purpose, accurate content, and enough context for a learner to understand where it fits. Include learning objectives when there are multiple outcomes; include prerequisites when prior knowledge is not obvious.

## 4. Teaching quality rules

### Explanation

- Start with the learner's problem or the concept's purpose when that helps motivation.
- Define unfamiliar terms when first introduced.
- Move from a simple mental model to precise technical behavior.
- Distinguish facts, recommendations, trade-offs, and implementation-specific behavior.
- Scale internal detail to the concept. Do not force deep internals into introductory topics that do not need them.

### Examples and implementation

- Prefer one evolving backend application and realistic scenarios where this creates continuity.
- Show runnable, version-aware examples where practical.
- State the environment, dependencies, and expected result.
- Explain important code and SQL rather than presenting unexplained blocks.
- Never invent execution output. Mark unexecuted instructions as `NOT YET RUN` and track important verification gaps.

### Exercises and solutions

- Exercises should assess the stated learning objective, not merely repeat the prose.
- Use a hint ladder where scaffolding is helpful: problem → Hint 1 → Hint 2 → Hint 3 (optional) → full solution.
- Do not reveal the solution before the learner has a reasonable chance to attempt the exercise. Use collapsible sections or a separate solution file where supported and appropriate.
- A full solution must explain the reasoning, important alternatives, and why common wrong approaches fail.
- Include expected outcomes and difficulty labels when they help learners choose and self-assess.

### Active recall and flashcards

These are related but distinct:

- **Active recall** prompts require explanation, comparison, diagnosis, prediction, or application without looking at the lesson.
- **Flashcards** are concise prompts and answers for durable facts, terminology, commands, distinctions, and small knowledge units.

Do not create flashcards just to increase card counts. Avoid duplicating large card sets in both lesson files and central revision decks. Keep a canonical source and link/index it.

### Production and security

- Explain production use cases only when the concept has meaningful production implications.
- Add security considerations when the concept creates, mitigates, or interacts with a security risk. Do not add a generic security section to unrelated lessons.
- For architecture and technology choices, explain when not to use the approach as well as when to use it.

### Resources

Prefer primary documentation, standards, authoritative references, and maintained learning resources. Explain why a resource is useful; avoid link collections without context.

## 5. Cross-topic consistency

- Each concept has one canonical teaching location.
- Other chapters link to the canonical explanation rather than copying it.
- Reuse shared terminology, project names, database names, API contracts, and code conventions consistently.
- A chapter README describes the chapter's purpose, prerequisites, reading path, projects/labs, and links to its topic files.
- Cross-chapter links should point to stable topic files, not broad chapter roots when a specific concept is intended.

## 6. Migration rules

1. Preserve the current course content and learning outcomes. Do not silently drop material.
2. Inventory headings and exercises before splitting a legacy chapter.
3. Split by coherent learning objectives and topic boundaries, not by equal file size or arbitrary heading count.
4. Keep related explanations together; avoid over-fragmentation into tiny files that interrupt reading.
5. Retain existing chapter numbers and stable topic identifiers where possible.
6. Update every inbound and outbound link, navigation table, anchor, revision reference, and project path affected by a move.
7. Remove the old monolithic chapter file only after its content has been migrated, links have been updated, and validation passes.
8. Do not create duplicate canonical copies during a staged migration. If a legacy file remains temporarily, mark it as the canonical source until its replacement is complete.
9. Migrate in small, reviewable batches and run the repository's documentation validation after each batch.

## 7. Completion criteria

A chapter migration is complete only when:

- The chapter directory has a useful `README.md` and a coherent topic map.
- All original learning objectives and required topics are accounted for.
- Each lesson has a clear scope and appropriate depth.
- Exercises, solutions, recall material, and resources are placed intentionally.
- Cross-links, navigation, and revision references work.
- Code examples and commands are either verified or honestly labeled as unverified.
- Markdown, link, anchor, and repository-specific validation passes.
- The chapter's status and remaining verification work are recorded in `docs/PROGRESS.md`.

## 8. Recommended migration order

Pilot the approach with:

1. **Chapter 01 — Web Fundamentals:** broad conceptual coverage, protocols, HTTP, and REST design.
2. **Chapter 03 — SQL and Database Design:** relational modeling, SQL, constraints, transactions, and the e-commerce project.

These chapters test different kinds of teaching material. Review the pilot before applying the structure to every remaining chapter. Chapter 04's existing directory is the reference for directory-based navigation, but its file boundaries and lesson composition should also be evaluated rather than copied mechanically.
