type side = Buy | Sell
type order_kind = Market | Limit of float
type strategy = Market_maker of { spread : float } | Momentum | Noise
type t
type intent = {
  agent_id : string;
  side : side;
  kind : order_kind;
  quantity : int;
}

val create : string -> strategy -> t
val id : t -> string
val strategy_name : t -> string
val decide : Random.State.t -> volatility:float -> price:float -> t -> intent list
val intent_to_yojson : tick:int -> serial:int -> intent -> Yojson.Safe.t
