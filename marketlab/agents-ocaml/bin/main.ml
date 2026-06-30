open Marketlab_agents
open Yojson.Safe.Util

let count = ref 20
let mix = ref "40,30,30"
let seed = ref 42

let parse_mix value =
  match String.split_on_char ',' value |> List.map int_of_string with
  | [mm; mom; noise] when mm + mom + noise > 0 -> (mm, mom, noise)
  | _ -> failwith "mix must be three comma-separated non-negative weights"

let make_agents () =
  let mm, mom, _ = parse_mix !mix in
  let total = max 1 (let (a, b, c) = parse_mix !mix in a + b + c) in
  List.init !count (fun i ->
    let bucket = i * total / max 1 !count in
    let strategy =
      if bucket < mm then Agent.Market_maker { spread = 0.20 }
      else if bucket < mm + mom then Agent.Momentum
      else Agent.Noise
    in
    Agent.create (Printf.sprintf "agent-%d" (i + 1)) strategy)

let () =
  Arg.parse
    [ ("--agents", Arg.Set_int count, "number of agents");
      ("--mix", Arg.Set_string mix, "market-maker,momentum,noise weights");
      ("--seed", Arg.Set_int seed, "random seed") ]
    ignore "marketlab-agents";
  let agents = make_agents () in
  let rng = Random.State.make [| !seed |] in
  try
    while true do
      let json = Yojson.Safe.from_string (input_line stdin) in
      let kind = json |> member "type" |> to_string in
      if kind = "tick" then begin
        let tick = json |> member "tick" |> to_int in
        let price = json |> member "price" |> to_float in
        let volatility = json |> member "volatility" |> to_float in
        let serial = ref 0 in
        let orders = agents |> List.concat_map (fun agent ->
          Agent.decide rng ~volatility ~price agent
          |> List.map (fun intent -> incr serial; Agent.intent_to_yojson ~tick ~serial:!serial intent)) in
        `Assoc [ ("type", `String "intents"); ("tick", `Int tick); ("orders", `List orders) ]
        |> Yojson.Safe.to_string |> print_endline;
        flush stdout
      end
    done
  with End_of_file -> ()
