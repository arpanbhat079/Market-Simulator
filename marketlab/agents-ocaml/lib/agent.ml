type side = Buy | Sell
type order_kind = Market | Limit of float
type strategy = Market_maker of { spread : float } | Momentum | Noise
type t = { id : string; strategy : strategy; mutable last_price : float option }
type intent = { agent_id : string; side : side; kind : order_kind; quantity : int }

let create id strategy = { id; strategy; last_price = None }
let id a = a.id
let strategy_name a = match a.strategy with Market_maker _ -> "market_maker" | Momentum -> "momentum" | Noise -> "noise"
let qty rng = 1 + Random.State.int rng 5

let decide rng ~volatility ~price agent =
  let result =
    match agent.strategy with
    | Market_maker { spread } ->
        let half = max 0.01 (spread *. (1. +. volatility)) /. 2. in
        [ { agent_id = agent.id; side = Buy; kind = Limit (max 0.01 (price -. half)); quantity = qty rng };
          { agent_id = agent.id; side = Sell; kind = Limit (price +. half); quantity = qty rng } ]
    | Momentum ->
        let side = match agent.last_price with Some p when price < p -> Sell | _ -> Buy in
        [ { agent_id = agent.id; side; kind = Market; quantity = qty rng } ]
    | Noise ->
        let side = if Random.State.bool rng then Buy else Sell in
        let kind =
          if Random.State.float rng 1. < 0.35 then Market
          else
            let offset = (Random.State.float rng 2. -. 1.) *. max 0.02 volatility in
            Limit (max 0.01 (price +. offset))
        in
        [ { agent_id = agent.id; side; kind; quantity = qty rng } ]
  in
  agent.last_price <- Some price;
  result

let intent_to_yojson ~tick ~serial intent =
  let side = match intent.side with Buy -> "buy" | Sell -> "sell" in
  let order_type, price = match intent.kind with Market -> ("market", 0.) | Limit p -> ("limit", p) in
  `Assoc [
    ("type", `String "submit");
    ("order_id", `String (Printf.sprintf "%s-%d-%d" intent.agent_id tick serial));
    ("agent_id", `String intent.agent_id);
    ("side", `String side);
    ("order_type", `String order_type);
    ("price", `Float price);
    ("quantity", `Int intent.quantity)
  ]
