# MarketLab JSON-line protocol

Every message is one UTF-8 JSON object followed by `\n`. Processes flush after each response. The orchestrator sends one command at a time and treats the matching engine's `book` response as the end of that command.

## Matching engine input

```json
{"type":"submit","order_id":"agent-1-4-1","agent_id":"agent-1","side":"buy","order_type":"limit","price":99.8,"quantity":4}
{"type":"submit","order_id":"agent-2-4-1","agent_id":"agent-2","side":"sell","order_type":"market","price":0,"quantity":2}
{"type":"cancel","order_id":"agent-1-4-1"}
{"type":"snapshot"}
```

`side` is `buy` or `sell`; `order_type` is `limit` or `market`. Price is ignored for market orders. IDs must be unique among live orders and quantity must be positive.

## Matching engine output

```json
{"type":"accepted","order_id":"agent-2-4-1","rested":false,"remaining":0}
{"type":"trade","maker_order_id":"agent-1-4-1","taker_order_id":"agent-2-4-1","maker_agent_id":"agent-1","taker_agent_id":"agent-2","price":99.8,"quantity":2}
{"type":"book","bids":[[99.8,2]],"asks":[[100.2,4]]}
{"type":"cancelled","order_id":"agent-1-4-1","found":true}
{"type":"error","message":"duplicate order id"}
```

Price levels in snapshots are `[price, aggregate_quantity]`; bids descend and asks ascend. Trades execute at the resting (maker) price.

## Agent engine

The orchestrator sends:

```json
{"type":"tick","tick":4,"price":100.1,"volatility":0.15}
```

The agent process replies once, with orders using the matching-engine schema:

```json
{"type":"intents","tick":4,"orders":[{"type":"submit","order_id":"agent-1-4-1","agent_id":"agent-1","side":"buy","order_type":"limit","price":99.9,"quantity":3}]}
```

## Browser stream

`/ws/simulations/{id}` sends `status`, `tick`, `complete`, or `error` events. Tick events contain `tick`, `price`, `spread`, per-tick `volume`, and `cumulative_volume`.
