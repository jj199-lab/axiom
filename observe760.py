"""Read public testnet data without a wallet."""
import asyncio
import json
import time

OWNER = "5CfXJsNAaNxo5k1mAFYV5kqsGF9FTrvAzbgStsHWvTqozebq"


def describe(g, pending, height):
    if (g["netuid"], g["network_registered_at"], g["owner_hotkey"], g["block"]) != (760, 8718812, OWNER, height):
        raise ValueError("Unexpected subnet or block")
    uid = g["hotkeys"].index(OWNER)
    active = g["active"][uid]
    permit = g["validator_permit"][uid]
    last = g["last_update"][uid]
    cutoff = g["activity_cutoff"]
    if not (type(active) is type(permit) is bool and type(last) is type(cutoff) is int
            and 0 <= last <= height and cutoff > 0 and g["hotkeys"].count(OWNER) == 1):
        raise ValueError("Invalid validator fields")
    return dict(checked=int(time.time()), block=height, last_update=last,
                active=active, permit=permit, registered=len(g["hotkeys"]),
                remaining=max(0, cutoff - (height - last)), validator_uid=uid,
                pending=sum(item["hotkey"] == OWNER for group in pending.values() for item in group),
                source="testnet-rpc")


async def observe():
    import bittensor as bt
    async with bt.Client(network="test") as client:
        height = await client.finalized_block()
        view = await client.at(height)
        return describe(await view.read("metagraph", netuid=760),
                        await view.read("timelocked_weight_commits", netuid=760), height)


if __name__ == "__main__":
    for attempt in range(3):
        try:
            print(json.dumps(asyncio.run(asyncio.wait_for(observe(), 40))))
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)
