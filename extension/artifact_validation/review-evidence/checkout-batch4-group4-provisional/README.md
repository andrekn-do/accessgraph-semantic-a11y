# Checkout Batch 4 Group 4 provisional contract

This inactive checkpoint contains one evidence-first provisional contract for `co-sem-092`. The case targets the empty-cart H2 on `CO-S017` at `/cart`, reached through Products -> Cart -> decrement Desk lamp quantity to zero. Direct Cart navigation produces the non-empty Cart state and is not an equivalent clean baseline.

The original clean attempt failed before browser startup because the runner did not support the empty-cart clean workflow. Commit `2cc0d0d924e4fbdf799ad9b2d5819847673361e2` added the reviewed `checkout-clean-v1` / `cart-empty` workflow. The new clean acquisition passed, while the compatible sealed seeded acquisition was reused without recapture.

Both selected targets are `state_0002`, `CO-S017`, `/cart`, with zero items and the same decrement trigger. The clean graph stops at the target (3 states, 2 transitions); the seeded graph continues afterward (6 states, 5 transitions). Bounded evidence retains each source graph but only detailed target-state artifacts, so it is not a full replay archive. The selected state remains comparable and production transition validation correctly remains `NOT_APPLICABLE` for this state-local, graph-helpful case.

The contract authorizes only `id:empty-cart-heading>#text[0]`, from `Your cart is empty` to `Cart items`, plus the corresponding region/heading accessible-name replacement. It does not authorize the Cart H1, empty-state explanation, Browse products control, navigation, quantity state, or any containing subtree.

Seeded evidence was consulted. The acquisitions occurred at different times, historical absolute paths may not be portable, and full source evidence remains externally sealed. Candidate recovery is deterministic evidence matching, not LLM confirmation. No clean-first semantic review, human accessibility-expert assessment, formal semantic assessment, authoritative approval, policy acceptance, or activation is claimed.
