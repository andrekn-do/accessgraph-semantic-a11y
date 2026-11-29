# bs-sem-125 graph-v2 contract revision

The historical review-pending contract records the `/confirmation` source canonical identity as an empty string. Graph-v2 represents the same observed absence as JSON `null`, matching the production graph-requirement identity model without inventing a canonical source state.

- Historical contract SHA-256: `c278d91c3d77f4c88a497422f7521c51987a2eec4dc76590b32ccf916c10d724`
- Graph-v2 contract SHA-256: `c944a152a38ed5658a6caf8f2656aba9e4d1784aaaf176be9c9335088b0bf5f6`
- Revision proposal SHA-256: `9c540f5872fa1d424fa8b52969b37f67d74ea0b8071caf7a04ce4561717e2c54`
- Source: `state_0000`, `/confirmation`, canonical state absent
- Destination: `state_0001`, `/services`, canonical `BS-S001`
- Trigger: `book-another-appointment`
- Destination comparison: `observed-destination`, equivalent

The mutation, candidate, transition, retained evidence, and historical files are otherwise unchanged. Graph-v2 remains pending independent review and has no authoritative approval or active-policy selection.
