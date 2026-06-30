open Marketlab_agents

let () =
  let rng = Random.State.make [| 7 |] in
  let maker = Agent.create "maker" (Agent.Market_maker { spread = 0.2 }) in
  (match Agent.decide rng ~volatility:0.1 ~price:100. maker with
   | [buy; sell] ->
       assert (buy.Agent.side = Agent.Buy && sell.Agent.side = Agent.Sell);
       (match buy.kind, sell.kind with
        | Agent.Limit bid, Agent.Limit ask -> assert (bid < 100. && ask > 100.)
        | _ -> assert false)
   | _ -> assert false);
  let momentum = Agent.create "mom" Agent.Momentum in
  ignore (Agent.decide rng ~volatility:0.1 ~price:100. momentum);
  match Agent.decide rng ~volatility:0.1 ~price:99. momentum with
  | [{ Agent.side = Agent.Sell; _ }] -> print_endline "agent tests passed"
  | _ -> assert false
