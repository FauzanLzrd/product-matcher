# How Product Matching Works

This document explains the three-step process the system uses to determine whether two products are the same or different. Think of it as a smart filtering system that progressively narrows down potential matches.

## The Three-Step Process

The matching process works like a funnel: it starts with many potential product pairs and progressively filters them through three layers to find the best matches.

```
Input: All possible product pairs
         ↓
    Step 1: Guardrails (Quick Filter)
         ↓
    Step 2: Signals (Detailed Comparison)
         ↓
    Step 3: Scoring (Final Decision)
         ↓
Output: Matched products with confidence scores
```

---

## Step 1: Guardrails - The Quick Filter

**Purpose**: Quickly eliminate obviously mismatched products before doing detailed analysis.

Think of guardrails as a first-pass filter that asks simple "deal-breaker" questions. If two products fail any of these checks, they're immediately rejected without further analysis.

### What Guardrails Check

1. **Concentration Match**: For fragrance products, if both products specify their concentration (like Eau de Parfum or Eau de Toilette), they must match exactly. A 50ml Eau de Parfum won't match a 50ml Eau de Toilette.

2. **Size Similarity**: If both products have size information (like 50ml vs 100ml), they must be reasonably close. The system allows a small tolerance (default 10%) for minor variations, but large differences are rejected.

3. **Price Similarity**: If both products have price information, they must be within an acceptable range. This helps filter out products that are clearly different market segments.

4. **Set vs Individual**: The system checks whether both products are individual items or part of a set/gift box. Individual products shouldn't match with sets.

### Why This Matters

Guardrails dramatically reduce the amount of work the system needs to do. Instead of doing detailed comparisons on every possible pair of products, it quickly eliminates 60-80% of obviously wrong matches. This makes the system much faster and more efficient.

**Example**: If you're comparing a 50ml Chanel No. 5 Eau de Parfum ($150) against a 100ml Chanel No. 5 Eau de Toilette ($80), the guardrails would reject this pair because:
- Different concentrations (EDP vs EDT)
- Different sizes (50ml vs 100ml)
- Different price points

---

## Step 2: Signals - The Detailed Comparison

**Purpose**: For products that pass the guardrails, compute detailed similarity scores across multiple attributes.

Signals are like individual "clues" or "evidence" that help determine if two products are the same. Each signal looks at a different aspect of the products and gives a score from 0.0 (no match) to 1.0 (perfect match).

### Types of Signals

#### Strong Signals (High Importance)

1. **GTIN Match**: GTIN (Global Trade Item Number) is a unique product identifier. If both products have the same GTIN, it's almost certainly a match. This is the strongest signal.

2. **MPN Match**: MPN (Manufacturer Part Number) is another unique identifier. Like GTIN, an exact match is very strong evidence.

3. **Brand Match**: Checks if the brand names match exactly or are very similar. Products from different brands are unlikely to be the same.

#### Medium Signals (Moderate Importance)

4. **Title Similarity**: Compares product titles using text similarity algorithms. Similar titles suggest the products might be the same, even if not identical.

5. **Volume Match**: Compares product sizes/volumes. Exact matches get high scores, close matches get moderate scores.

6. **Price Similarity**: Compares prices (normalized to the same currency). Similar prices suggest the products are in the same market segment.

#### Weak Signals (Supporting Evidence)

7. **Description Similarity**: Compares product descriptions for additional context.

8. **Attribute Overlap**: Checks how many other attributes (like color, scent notes, packaging) match.

### How Signals Are Computed

Each signal function independently analyzes the two products and returns:
- A score (0.0 to 1.0)
- A reason (why it got that score)
- Whether the signal is present (both products have this attribute)

**Example**: Comparing two products:
- GTIN: Both have GTIN "1234567890123" → Score: 1.0, Reason: "gtin_exact"
- Brand: "Chanel" vs "Chanel" → Score: 1.0, Reason: "brand_exact"
- Title: "Chanel No. 5 EDP 50ml" vs "Chanel No. 5 Eau de Parfum 50ml" → Score: 0.85, Reason: "title_similarity"
- Price: $150 vs $152 → Score: 0.95, Reason: "price_close"

---

## Step 3: Scoring - The Final Decision

**Purpose**: Combine all the signal scores into a single confidence score that represents how likely two products are the same.

Scoring is like a judge weighing all the evidence and making a final decision. It takes all the individual signal scores and combines them using weights to produce a final confidence score.

### How Scoring Works

1. **Weight Assignment**: Each signal type is assigned a weight based on how important it is. For example:
   - GTIN match: 0.50 (very important)
   - Brand match: 0.15 (important)
   - Title similarity: 0.10 (moderately important)
   - Price similarity: 0.05 (less important)

2. **Weight Normalization**: The system can normalize weights so they sum to 1.0, making it easier to interpret the final score.

3. **Score Calculation**: For each signal, multiply the signal score by its weight, then sum all the weighted scores.

4. **Confidence Threshold**: The final score is compared against a minimum confidence threshold (default 0.5). If the score is above this threshold, the products are considered a match.

### Example Calculation

Using the example from Step 2:

| Signal | Score | Weight | Weighted Contribution |
|--------|-------|--------|----------------------|
| GTIN | 1.0 | 0.50 | 0.50 |
| Brand | 1.0 | 0.15 | 0.15 |
| Title | 0.85 | 0.10 | 0.085 |
| Price | 0.95 | 0.05 | 0.0475 |
| **Total** | | **0.80** | **0.7825** |

**Final Confidence Score**: 0.78 (78% confidence)

Since 0.78 > 0.5 (the minimum threshold), this would be considered a match.

### Output

For each product pair, the scoring system produces:
- **Confidence Score**: A number from 0.0 to 1.0 indicating how likely the products match
- **Match Reasons**: A list of which signals contributed positively to the match
- **Guardrail Reasons**: If guardrails failed, which rules were violated
- **Individual Signal Scores**: The detailed breakdown of each signal's contribution

---

## Putting It All Together

### Complete Example

Let's walk through a complete example matching two products:

**Product A (Client)**:
- Title: "Chanel No. 5 Eau de Parfum 50ml"
- Brand: "Chanel"
- GTIN: "1234567890123"
- Price: $150
- Concentration: "EDP"
- Volume: 50ml

**Product B (Competitor)**:
- Title: "Chanel No. 5 EDP 50ml Spray"
- Brand: "Chanel"
- GTIN: "1234567890123"
- Price: $152
- Concentration: "EDP"
- Volume: 50ml

**Step 1: Guardrails**
- Concentration: Both "EDP" → ✓ Pass
- Volume: Both 50ml → ✓ Pass
- Price: $150 vs $152 (within tolerance) → ✓ Pass
- Set status: Both individual items → ✓ Pass
- **Result**: Passes guardrails, proceed to signals

**Step 2: Signals**
- GTIN: Exact match → Score: 1.0
- Brand: Exact match → Score: 1.0
- Title: Very similar → Score: 0.90
- Volume: Exact match → Score: 1.0
- Price: Very close → Score: 0.95

**Step 3: Scoring**
Using weights: GTIN (0.50), Brand (0.15), Title (0.10), Volume (0.15), Price (0.10)

- Weighted Score = (1.0 × 0.50) + (1.0 × 0.15) + (0.90 × 0.10) + (1.0 × 0.15) + (0.95 × 0.10)
- Weighted Score = 0.50 + 0.15 + 0.09 + 0.15 + 0.095
- **Final Confidence**: 0.985 (98.5%)

**Result**: High-confidence match! These products are almost certainly the same.

---

## Key Benefits of This Approach

1. **Efficiency**: Guardrails eliminate obvious mismatches quickly, saving computational resources.

2. **Accuracy**: Multiple signals provide comprehensive evidence, reducing false positives and false negatives.

3. **Flexibility**: Weights and thresholds can be tuned for different use cases or product categories.

4. **Transparency**: The system provides detailed explanations for why products matched or didn't match.

5. **Scalability**: The layered approach works well for both small datasets and large-scale deployments.

---

## Configuration Tips

### Adjusting Guardrails

- Make guardrails stricter if you're getting too many false matches
- Make guardrails more lenient if you're missing valid matches
- Adjust tolerance values based on your data quality

### Tuning Signal Weights

- Give higher weights to signals that are most reliable for your domain
- Lower weights for signals that are noisy or inconsistent
- Consider the availability of data: if GTINs are rarely available, don't give them high weight

### Setting Confidence Thresholds

- Higher threshold (0.7-0.9): Fewer matches, but higher precision (good for critical applications)
- Lower threshold (0.3-0.5): More matches, but lower precision (good for exploratory analysis)
- Default (0.5): Balanced approach for most use cases

---

## Common Questions

**Q: Why not just use GTIN matching?**
A: GTINs are great when available, but many products don't have them, or they're inconsistent across sources. The multi-signal approach provides robustness even when perfect identifiers are missing.

**Q: Can the system handle products in different languages?**
A: The title and description signals use text similarity algorithms that can handle some language differences, but for best results, normalize text to a common language first.

**Q: How do I know if my matches are accurate?**
A: Review the output files and check the confidence scores and match reasons. Start with a small sample and manually verify results, then adjust configuration as needed.

**Q: What if two products have the same title but are actually different?**
A: The guardrails and other signals (like GTIN, price, volume) should catch these differences. If they don't, you may need to add additional guardrails or adjust weights.
