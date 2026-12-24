--!strict
-- A private time trial per player. The server owns gate times, lanes and score.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local steer = game:GetService("ReplicatedStorage"):WaitForChild("Steer") :: RemoteEvent
Players.CharacterAutoLoads = false

local COUNT = 18
local random = Random.new()
type Run = {
	route: { number },
	lane: number,
	gate: number,
	due: number,
	interval: number,
	hull: number,
	streak: number,
	score: number,
	best: number,
	phase: string,
	last: number,
}
local runs: { [Player]: Run } = {}

local function sync(player: Player, run: Run)
	player:SetAttribute("Lane", run.lane)
	player:SetAttribute("Hull", run.hull)
	player:SetAttribute("Score", run.score)
	player:SetAttribute("Best", run.best)
	player:SetAttribute("Streak", run.streak)
	player:SetAttribute("Gate", run.gate)
	player:SetAttribute("Due", run.due)
	player:SetAttribute("Interval", run.interval)
	player:SetAttribute("Phase", run.phase)
end

local function start(player: Player, now: number, best: number): Run
	local route = { 2 }
	for i = 2, COUNT do
		-- Every change is one lane, with occasional straights.
		local prev = route[i - 1]
		route[i] = if random:NextNumber() < 0.18 then prev elseif prev == 2 then random:NextInteger(0, 1) * 2 + 1 else 2
	end
	player:SetAttribute("Route", table.concat(route))
	return {
		route = route,
		lane = 2,
		gate = 1,
		due = now + 2.8,
		interval = 1.65,
		hull = 3,
		streak = 0,
		score = 0,
		best = best,
		phase = "Race",
		last = now,
	}
end

local function advance(run: Run, now: number)
	while run.phase == "Race" and now >= run.due do
		if run.lane == run.route[run.gate] then
			run.streak += 1
			run.score += 100 + 25 * math.min(run.streak - 1, 4)
			run.best = math.max(run.best, run.score)
		else
			run.hull -= 1
			run.streak = 0
		end
		if run.hull == 0 or run.gate == COUNT then
			run.phase = if run.hull == 0 then "Wipeout" else "Finish"
			run.last = now
			break
		end
		run.gate += 1
		run.interval = 1.65 - 0.04 * (run.gate - 1)
		run.due += run.interval
	end
end

steer.OnServerEvent:Connect(function(player: Player, command: unknown)
	if command ~= "Start" and command ~= "Left" and command ~= "Right" then
		return
	end
	if player.Presence ~= Enum.PlayerPresence.Connected then
		return
	end
	local now = workspace:GetServerTimeNow()
	local run = runs[player]
	if run and now - run.last < 0.09 then
		return
	end
	if command == "Start" then
		if run and (run.phase == "Race" or now - run.last < 0.6) then
			return
		end
		run = start(player, now, if run then run.best else 0)
		runs[player] = run
	elseif run and run.phase == "Race" then
		-- Resolve overdue gates before steering, even between simulation frames.
		advance(run, now)
		if run.phase == "Race" then
			run.last = now
			run.lane = math.clamp(run.lane + (if command == "Left" then -1 else 1), 1, 3)
		end
	else
		return
	end
	sync(player, run)
end)

RunService.Heartbeat:Connect(function()
	local now = workspace:GetServerTimeNow()
	for player, run in runs do
		if run.phase == "Race" and now >= run.due then
			advance(run, now)
			sync(player, run)
		end
	end
end)
Players.PlayerRemoving:Connect(function(player)
	runs[player] = nil
end)
