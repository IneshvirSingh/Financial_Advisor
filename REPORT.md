# AI-Powered Financial Decision Assistant
## Project Report

**Project Title:** AI-Powered Financial Decision Assistant using Retrieval-Augmented Generation (RAG)

**Technologies Used:** Python, FastAPI, React, FAISS, sentence-transformers

---

## 1. Project Overview

We built a financial decision support tool that helps everyday people make better choices about loans and EMIs. Instead of spending hours reading financial articles or asking friends who may not know much, a person can simply type something like:

> "Should I take a 15 lakh home loan at 8.5% for 10 years? My salary is 65,000 per month."

The system then:
- Understands what you are asking
- Calculates your EMI, total interest, and total payment
- Checks if you can afford it based on your income
- Pulls relevant financial rules from a knowledge base
- Gives you a clear verdict: **Good**, **Moderate**, **Risky**, or **Avoid**
- Suggests alternatives (shorter tenure, lower rate, bigger down payment)
- Shows charts so you can see where your money goes

This is not a chatbot. It is a decision-support system. It does real math, retrieves real financial rules, and gives structured, actionable advice.

---

## 2. System Architecture

The system has three main parts: a React frontend, a FastAPI backend, and a data layer with the financial knowledge base.

```
                     USER
                       |
                       v
          +------------------------+
          |   React Frontend       |
          |   (Warm, Human UI)     |
          |   - Query Form         |
          |   - Results Dashboard  |
          |   - Charts             |
          +----------+-------------+
                     |
                     | HTTP / JSON
                     v
          +------------------------+
          |   FastAPI Backend      |
          |                        |
          |  +------------------+  |
          |  | Query Parser     |  |  <-- Understands what you typed
          |  +------------------+  |
          |          |             |
          |          v             |
          |  +------------------+  |
          |  | Financial Calc   |  |  <-- Calculates EMI, interest
          |  +------------------+  |
          |          |             |
          |          v             |
          |  +------------------+  |
          |  | RAG Pipeline     |  |  <-- Finds relevant rules from
          |  | (FAISS + embed)  |  |      knowledge base
          |  +------------------+  |
          |          |             |
          |          v             |
          |  +------------------+  |
          |  | Decision Engine  |  |  <-- Combines everything
          |  +------------------+  |      to make final verdict
          |          |             |
          |          v             |
          |  +------------------+  |
          |  | LLM Service      |  |  <-- Generates explanation
          |  +------------------+  |      (OpenAI or rule-based)
          |                        |
          +------------------------+
                     |
                     v
          +------------------------+
          |   Knowledge Base       |
          |   (60 entries in JSON) |
          |   - Loan rules         |
          |   - EMI guidelines     |
          |   - Savings heuristics |
          +------------------------+
```

**How a request flows:**

1. User types a question in the frontend
2. Frontend sends it to the backend via HTTP
3. Backend parses the query to extract numbers (amount, rate, tenure)
4. Financial calculator computes EMI, total interest, amortization
5. RAG pipeline searches the knowledge base for relevant rules
6. Decision engine scores the loan using multiple factors
7. LLM service generates a human-readable explanation
8. Everything is packaged and sent back to the frontend
9. Frontend displays the decision, stats, charts, and alternatives

---

## 3. RAG (Retrieval-Augmented Generation) - The Core Innovation

### What is RAG?

RAG stands for **Retrieval-Augmented Generation**. It's a technique where instead of asking an AI model to generate answers purely from its memory, we first **retrieve** relevant information from a knowledge base, and then **augment** the AI's response with that information.

Think of it like this: instead of asking someone to answer from the top of their head, you first hand them the relevant pages from a textbook, and then ask them to answer using those pages.

```
        Traditional AI                    RAG Approach
  +-------------------+           +-------------------+
  |   User Question   |           |   User Question   |
  |                   |           |                   |
  +--------+----------+           +--------+----------+
           |                               |
           v                               v
  +-------------------+           +-------------------+
  |   AI Model alone  |           | Search Knowledge  |
  |   (may hallucinate|           | Base (FAISS)      |
  |    or be wrong)   |           +--------+----------+
  +--------+----------+                    |
           |                               v
           v                      +-------------------+
  +-------------------+           | Relevant Rules +  |
  |   Response        |           | User Question     |
  |   (unreliable)    |           +--------+----------+
  +-------------------+                    |
                                           v
                                  +-------------------+
                                  | AI Model with     |
                                  | context (accurate) |
                                  +--------+----------+
                                           |
                                           v
                                  +-------------------+
                                  | Response          |
                                  | (grounded + right)|
                                  +-------------------+
```

### Why RAG instead of plain LLM?

A plain LLM (like ChatGPT used directly) has several problems for financial advice:

1. **It can make up numbers.** LLMs sometimes "hallucinate" facts that sound correct but are wrong.
2. **It doesn't know your specific financial rules.** Indian loan rules, EMI thresholds, and RBI guidelines are not reliably built into general AI models.
3. **It can't do math reliably.** LLMs are language models, not calculators. Asking them to calculate EMI often gives wrong results.

RAG solves all three:
- We do the math ourselves (financial_calculator.py handles EMI formulas)
- We retrieve specific, verified rules from our knowledge base (not hallucinated)
- The LLM only generates the explanation text, using the facts we provide

### How FAISS Retrieval Works in Our System

FAISS (Facebook AI Similarity Search) is a library for fast similarity search among vectors.

Here's what happens step by step:

```
  STEP 1: INDEXING (happens once at startup)
  
  Knowledge Base (60 entries)
       |
       v
  Each entry converted to text
  "Topic: Home Loan Affordability..."
       |
       v
  sentence-transformers model
  encodes each text into a
  384-dimensional vector (numbers)
       |
       v
  All vectors stored in FAISS index
  (like a smart filing cabinet)


  STEP 2: RETRIEVAL (happens per query)
  
  User query: "15 lakh home loan at 8.5%"
       |
       v
  Same model converts query to
  a 384-dimensional vector
       |
       v
  FAISS finds the 5 most similar
  vectors (cosine similarity)
       |
       v
  Returns the matching knowledge
  base entries (rules, advice, context)
```

The key insight is that **similar questions produce similar vectors**. So when someone asks about a "15 lakh home loan", FAISS finds entries about home loan affordability, EMI ratios, and tenure decisions because those entries have similar vector representations.

### How Retrieved Context + Reasoning Combine

Once we have the relevant rules from FAISS, the decision engine combines them with the calculated numbers:

```
  Retrieved Rules:                    Calculated Numbers:
  - EMI < 30% income = safe          - EMI = Rs.18,598
  - 20-year tenure doubles interest   - Total interest = 7.3L
  - Home loan at 8.5% is competitive  - EMI/Income = 28.6%
       |                                    |
       +------------------------------------+
                       |
                       v
              Decision Engine
              scores each factor
                       |
                       v
            Verdict: GOOD (88% confidence)
            + Reasoning text
            + Alternative suggestions
```

### Why This Matters for Financial Decisions

Financial decisions are not opinion questions. They have right and wrong answers based on math and established rules. RAG is perfect because:

1. **The math is exact.** Our calculator uses the standard EMI formula, not guesswork.
2. **The rules are verified.** Our knowledge base contains 60 real financial scenarios reviewed for accuracy.
3. **The advice is grounded.** Every recommendation points back to specific numbers and rules, not vague suggestions.

---

## 4. Explanation of Key Modules

### 4.1 financial_calculator.py

This module does all the number crunching. It implements:

- **EMI Calculation:** Uses the standard reducing balance formula:
  `EMI = P x r x (1+r)^n / ((1+r)^n - 1)`
  where P = principal, r = monthly rate, n = total months

- **Total Interest:** EMI multiplied by months, minus the principal

- **Affordability Assessment:** Divides your EMI by your monthly income. Under 30% is safe, 30-40% is moderate, 40-50% is risky, above 50% means avoid.

- **Amortization Schedule:** Month-by-month breakdown of how much goes to principal vs interest. Early months pay mostly interest, later months pay mostly principal.

- **Alternative Generation:** Creates scenarios like "what if you took a shorter tenure" or "what if you negotiated 0.5% lower rate" so the user can compare options.

- **What-If Analysis:** Compares several rate and tenure combinations side by side.

### 4.2 query_parser.py

This module reads the user's question and extracts the numbers from it. It uses regex (regular expressions) to find:

- **Loan amount:** Handles formats like "15L", "15 lakhs", "1500000", "Rs. 15,00,000"
- **Interest rate:** Finds "8.5%", "at 8.5 percent", "rate of 8.5"
- **Tenure:** Finds "10 years", "for 10 yr", "120 months"
- **Income:** Finds "salary 65000", "income 1.2 lakh", "earning 65K"
- **Loan type:** Detects words like "home", "car", "personal", "education"

For example, when you type "Should I take a 15 lakh home loan at 8.5% for 10 years?", it extracts:
- Amount: 15,00,000
- Rate: 8.5
- Tenure: 10
- Type: home

### 4.3 rag_pipeline.py

This is the core RAG engine. It does four things:

1. **Loads** the 60-entry knowledge base from JSON
2. **Chunks** each entry into a text block combining scenario, rules, and advice
3. **Embeds** each chunk using the sentence-transformers model (all-MiniLM-L6-v2), creating 384-dimensional vectors
4. **Indexes** all vectors in FAISS for fast similarity search

When a query comes in, it:
1. Encodes the query into the same vector space
2. Searches FAISS for the 5 most similar chunks
3. Returns the matching rules and advice

The model is small (about 80MB) and runs locally, so no external API calls are needed for retrieval.

### 4.4 decision_engine.py

This is the orchestrator. It ties everything together:

1. Calls query_parser to understand the input
2. Calls financial_calculator to crunch the numbers
3. Calls rag_pipeline to retrieve relevant rules
4. Runs a multi-factor scoring algorithm that considers:
   - EMI to income ratio (most important)
   - Interest rate vs market benchmarks for that loan type
   - Total interest burden relative to principal
   - Tenure length considerations
   - User's risk appetite
5. Converts the score into a decision: Good, Moderate, Risky, or Avoid
6. Calls llm_service to generate a readable explanation
7. Generates alternatives and what-if comparisons

---

## 5. Challenges and Solutions

### Challenge 1: Making the system work without an API key
Most RAG projects need an OpenAI API key, which costs money. We solved this by building a complete rule-based response generator as a fallback. The system works perfectly without any external API. If a user does have an OpenAI key, the responses get richer, but the system is fully functional without one.

### Challenge 2: Parsing diverse query formats
People write amounts in many ways: "15L", "15 lakhs", "1500000", "Rs. 15,00,000". We wrote comprehensive regex patterns that handle all common Indian financial number formats, including lakhs, crores, and the Indian comma system.

### Challenge 3: Making financial advice trustworthy
AI can hallucinate numbers. We solved this by never letting the AI do the math. The financial_calculator.py uses exact formulas. The AI only generates the explanation text, working with numbers we already computed and verified.

### Challenge 4: Making the UI feel human
AI-generated interfaces often feel cold and corporate. We used warm colors (cream background, teal accents), serif headings (Lora font), friendly greetings based on time of day, and natural language throughout. The UI feels like talking to a knowledgeable friend, not using a sterile banking tool.

### Challenge 5: Building the knowledge base
We created 60 realistic financial scenarios covering home loans, personal loans, car loans, education loans, savings rules, debt management, and general financial planning. Each entry includes a scenario, context, rules, outcome, and advice to make the RAG retrieval meaningful.

---

## 6. Conclusion

This project demonstrates how RAG can be applied to real-world financial decision-making. Instead of building a generic chatbot, we built a structured decision-support system that:

- Does real math (not AI guesses)
- Retrieves verified rules (not hallucinated advice)
- Presents clear verdicts (not vague suggestions)
- Shows visual breakdowns (not just text walls)
- Offers alternatives (not just yes/no answers)

The system successfully handles the three demo scenarios:
1. A 15L home loan at 8.5% for 10 years (Verdict: Good, EMI: 18,598, 29% of income)
2. A 5L personal loan at 14% for 3 years (Verdict: Risky, EMI: 17,087, 43% of income)
3. A 4L car loan at 9% for 5 years (Verdict: Good, EMI: 8,303, 18% of income)

The RAG pipeline with FAISS and sentence-transformers provides fast, accurate retrieval of relevant financial rules, and the modular architecture makes it easy to add new loan types, rules, or features in the future.

---

*Total files: 37 | Backend: Python/FastAPI | Frontend: React/Vite | Data: 60 financial scenarios | RAG: FAISS + sentence-transformers*
