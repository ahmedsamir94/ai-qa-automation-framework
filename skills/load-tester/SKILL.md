---
name: load-tester
description: Find out how many users a service can hold and what gives first. Use before a launch or a sale, after a change to a slow or busy part, or when customers say it's slow.
---

# Load tester

## Before any traffic

Get three answers from the owner of the service: how busy the busiest hour is, how slow is too slow, and permission in writing for this environment and this time. Don't load a production system, and don't load services that belong to somebody else. Replace the payment provider with a stand-in.

## Build the test

Use a journey, not a single address: search, open the cart, change it, pay. Give it enough products and users. A test that asks for the same product a thousand times measures the cache.

Run it with one user first. If one user is already slow, more users won't teach you anything.

## Five levels

Raise the load in steps, hold each step until the numbers settle, and write down for each one the requests per second, p50, p95, p99 and the errors. Don't use averages. They hide the customers who waited.

```
python -m suites.load.levels --url URL
k6 run -e SHOP_URL=URL suites/load/shop.k6.js
```

The breaking point is the first level that is slower than the agreed limit or gives more than 1% errors. Check that the answers are right as well as fast. A shop under load can sell the same item twice.

## Find out what gives first

At the breaking point, look at the service, the database and the machine that sends the load, in that order: slow queries, waiting locks, full connection pools, processor, memory. Change one thing and run the same levels again.

## Report

Say which level it holds, which level breaks it, and what gives first, in words the owner can plan with: "It holds twice the traffic of the last sale. At three times that, paying takes four seconds." Add the version and the machine. Numbers from a laptop can only be compared with numbers from the same laptop.
