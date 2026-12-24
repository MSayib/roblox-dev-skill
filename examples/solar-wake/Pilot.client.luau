--!strict
-- The track is a local diorama. Only the server advances the round.
local player = game:GetService("Players").LocalPlayer
local storage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")
local drive = storage:WaitForChild("Drive")
local steer = storage:WaitForChild("Steer") :: RemoteEvent
local camera = workspace.CurrentCamera :: Camera
local rgb, v, cf = Color3.fromRGB, Vector3.new, CFrame.new
local angle = CFrame.Angles
local mint, pink, gold = rgb(45, 248, 248), rgb(255, 48, 106), rgb(255, 200, 62)
local ink, white, steel = rgb(15, 11, 42), rgb(244, 249, 255), rgb(65, 45, 122)
local rng = Random.new(73)
local scene = Instance.new("Folder")
scene.Name = "Sunset"
scene.Parent = workspace
camera.CameraType = Enum.CameraType.Scriptable
camera.FieldOfView = 62
camera.Focus = cf(0, 2, -12)
Lighting.ClockTime = 17.8
Lighting.Brightness = 1.7
Lighting.Ambient = rgb(139, 115, 190)
Lighting.OutdoorAmbient = rgb(150, 121, 182)
Lighting.FogColor = rgb(215, 85, 139)
Lighting.FogStart = 75
Lighting.FogEnd = 380
local bloom = Instance.new("BloomEffect")
bloom.Intensity, bloom.Size, bloom.Threshold = 0.55, 26, 1
bloom.Parent = camera

local function part(size: Vector3, pose: CFrame, color: Color3, lit: boolean?, parent: Instance?): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	p.Size, p.CFrame, p.Color = size, pose, color
	p.Material = if lit then Enum.Material.Neon else Enum.Material.SmoothPlastic
	p.Parent = parent or scene
	return p
end

-- Striped solar disc, distant islands and a sea of broken reflections.
for i = 0, 35 do
	local h = i * 3
	part(v(860, 3.1, 1), cf(0, h - 5, -222), rgb(255, 119, 98):Lerp(rgb(38, 11, 91), math.min(h / 82, 1)), true)
end
for i = -20, 20 do
	local width = 2 * math.sqrt(21 * 21 - i * i)
	if i > 0 or i % 4 ~= 0 then
		part(v(width * 1.35, 1.37, 1), cf(0, 25 + i * 1.35, -178), pink:Lerp(rgb(255, 241, 111), (i + 20) / 40), true)
	end
end
for _, side in { -1, 1 } do
	for i = 1, 24 do
		local x = side * (20 + i * 6)
		local h = rng:NextNumber(8, 35) + i * 0.8
		part(v(h, h, 32), cf(x, -h * 0.29, -118 + rng:NextNumber(-16, 16)) * angle(0, 0, 0.78), steel)
	end
end
part(v(520, 1, 500), cf(0, -3, 0), rgb(54, 25, 101))
for _ = 1, 135 do
	local x, z = rng:NextNumber(-85, 85), rng:NextNumber(-90, 5)
	part(v(rng:NextNumber(1, 9), 0.06, 0.13), cf(x, -2.45, z), if math.abs(x) < 20 then pink else steel, true)
end
part(v(18, 0.4, 210), cf(0, -0.2, -85), ink)
for _, x in { -9, -3, 3, 9 } do
	local edge = math.abs(x) == 9
	part(v(if edge then 0.21 else 0.07, 0.08, 210), cf(x, 0, -85), if edge then mint else steel, true)
end
local ticks: { Part } = {}
for i = 1, 28 do
	table.insert(ticks, part(v(18, 0.04, 0.08), cf(), rgb(89, 44, 140), true))
end
local pylons: { Model } = {}
for i = 1, 9 do
	local pair = Instance.new("Model")
	pair.Parent = scene
	for _, sign in { -1, 1 } do
		local pose = cf(11 * sign, 2, 0) * angle(0, 0, -sign * 0.27)
		local post = part(v(1.3, 10, 1.6), pose, ink, false, pair)
		if sign == -1 then
			pair.PrimaryPart = post
		end
		part(v(1.4, 0.45, 1.7), pose * cf(0, 4, 0), pink, true, pair)
		part(v(0.22, 4, 0.08), pose * cf(0, 1, 0.82), mint, true, pair)
	end
	table.insert(pylons, pair)
end

local ship = Instance.new("Model")
ship.Name, ship.Parent = "Kite", scene
ship.PrimaryPart = part(v(1.9, 0.55, 3.9), cf(), ink, false, ship)
part(v(1.6, 0.55, 3.3), cf(0, 0.36, -0.3), white, false, ship)
part(v(1.1, 0.48, 1.9), cf(0, 0.76, 0) * angle(-0.13, 0, 0), rgb(16, 28, 68), false, ship)
part(v(1.25, 0.21, 0.12), cf(0, 0.22, 2), pink, true, ship)
for _, sign in { -1, 1 } do
	local wing = cf(sign * 1.17, 0.14, 0.18) * angle(0, sign * 0.47, sign * 0.12)
	part(v(1.02, 0.42, 3.55), wing, white, false, ship)
	part(v(0.19, 0.06, 3.6), wing * cf(0, 0.23, 0), pink, true, ship)
	part(v(0.52, 0.65, 2.35), cf(sign * 1.82, 0.14, 1), steel, false, ship)
	part(v(0.39, 0.41, 0.22), cf(sign * 1.82, 0.14, 2.22), mint, true, ship)
	local jet = part(v(0.23, 0.2, 3.4), cf(sign * 1.82, 0.14, 3.97), mint, true, ship)
	jet.Transparency = 0.32
	part(v(0.16, 1.14, 1), cf(sign * 1.82, 0.82, 1.36) * angle(-0.45, 0, -sign * 0.3), pink, true, ship)
end

local gates: { { Model } } = {}
for _ = 1, 4 do
	local row: { Model } = {}
	for lane = 1, 3 do
		local model = Instance.new("Model")
		model.Parent = scene
		local good = lane == 1 -- slot one follows the target lane
		local root = part(v(5.7, 0.14, 0.4), cf(), if good then mint else pink, true, model)
		model.PrimaryPart = root
		if good then
			for _, sign in { -1, 1 } do
				part(v(0.18, 4.4, 0.3), cf(sign * 2.68, 2.2, 0), mint, true, model)
			end
			part(v(5.5, 0.22, 0.4), cf(0, 4.4, 0), mint, true, model)
			part(v(1.45, 1.45, 0.45), cf(0, 2.3, 0) * angle(0, 0, math.pi / 4), gold, true, model)
			part(v(0.73, 0.73, 0.5), cf(0, 2.3, 0) * angle(0, 0, math.pi / 4), white, true, model)
		else
			part(v(5.6, 1.9, 0.9), cf(0, 1, 0), rgb(82, 13, 58), false, model)
			part(v(5.6, 0.13, 1), cf(0, 2, 0), pink, true, model)
			for j = -2, 2 do
				part(v(0.38, 1.6, 0.15), cf(j, 1, 0.48) * angle(0, 0, -0.43), pink, true, model)
			end
		end
		table.insert(row, model)
	end
	table.insert(gates, row)
end

local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn, gui.Parent = "SolarWake", false, player:WaitForChild("PlayerGui")
local function label(name: string, x: number, y: number, w: number, h: number, color: Color3): TextLabel
	local t = Instance.new("TextLabel")
	t.Name, t.AnchorPoint, t.Position, t.Size =
		name, Vector2.new(0.5, 0.5), UDim2.fromScale(x, y), UDim2.fromScale(w, h)
	t.Text, t.TextScaled, t.TextColor3, t.Font = "", true, color, Enum.Font.GothamBlack
	t.TextStrokeTransparency, t.TextStrokeColor3, t.BackgroundTransparency, t.Parent = 0.25, ink, 1, gui
	return t
end
local function button(name: string, x: number, w: number, caption: string): TextButton
	local b = Instance.new("TextButton")
	b.Name, b.AnchorPoint, b.Position, b.Size =
		name, Vector2.new(0.5, 0.5), UDim2.fromScale(x, 0.87), UDim2.fromScale(w, 0.103)
	b.BackgroundColor3, b.TextColor3, b.Font, b.Text, b.TextScaled = ink, mint, Enum.Font.GothamBold, caption, true
	local pad = Instance.new("UIPadding")
	pad.PaddingTop, pad.PaddingBottom = UDim.new(0.24, 0), UDim.new(0.24, 0)
	pad.Parent = b
	Instance.new("UICorner", b).CornerRadius = UDim.new(0.26, 0)
	local stroke = Instance.new("UIStroke")
	stroke.ApplyStrokeMode, stroke.Color, stroke.Thickness, stroke.Parent = Enum.ApplyStrokeMode.Border, mint, 2, b
	b.Parent = gui
	local action = drive:WaitForChild(name) :: InputAction
	local click = Instance.new("InputBinding")
	click.UIButton, click.Parent = b, action
	action.Pressed:Connect(function()
		steer:FireServer(name)
	end)
	return b
end
local band = Instance.new("Frame")
band.Name, band.Size, band.Position = "Dashboard", UDim2.fromScale(1, 0.25), UDim2.fromScale(0, -0.05)
band.BorderSizePixel, band.BackgroundColor3, band.BackgroundTransparency = 0, ink, 0.22
band.Parent = gui
local title = label("Title", 0.5, 0.29, 0.85, 0.16, white)
local help = label("Help", 0.5, 0.43, 0.82, 0.05, gold)
local score = label("Points", 0.5, 0.078, 0.34, 0.078, white)
local hull = label("Hull", 0.145, 0.08, 0.25, 0.054, pink)
local progress = label("Progress", 0.852, 0.08, 0.26, 0.05, mint)
local combo = label("Combo", 0.5, 0.152, 0.6, 0.039, gold)
local launch = button("Start", 0.5, 0.39, "START   /   SPACE")
local left = button("Left", 0.14, 0.18, "<   A")
local right = button("Right", 0.86, 0.18, "D   >")
local function attr(k: string): any
	return player:GetAttribute(k)
end
local function refresh()
	local phase = attr("Phase")
	local racing = phase == "Race"
	band.Visible = racing
	launch.Visible, left.Visible, right.Visible = not racing, racing, racing
	score.Visible, hull.Visible, progress.Visible, combo.Visible = racing, racing, racing, racing
	title.Visible, help.Visible = not racing, not racing
	if racing then
		score.Text = string.format("%06d", attr("Score"))
		progress.Text = string.format("GATE  %02d / %d", attr("Gate"), #attr("Route"))
		hull.Text = "HULL  " .. string.rep("◆ ", attr("Hull"))
		combo.Text = if attr("Streak") > 0
			then string.format("%d   IN A ROW", attr("Streak"))
			else "A / D    •    AIM FOR GOLD"
	elseif phase then
		title.Text = if phase == "Finish" then "FINISH" else "WIPEOUT"
		help.Text = string.format("%d  PTS     /     BEST  %d", attr("Score"), attr("Best"))
		launch.Text = "RETRY   /   SPACE"
	else
		title.Text = "SOLAR WAKE"
		help.Text = "CHASE GOLD   /   DODGE RED   /   18 GATES"
	end
end
player.AttributeChanged:Connect(refresh)
refresh()

local x, travel = 0, 0
local function render(dt: number)
	local racing = attr("Phase") == "Race"
	local route: string = if racing then attr("Route") else "2123"
	local gate: number = if racing then attr("Gate") else 1
	local eta: number = if racing then attr("Due") - workspace:GetServerTimeNow() else 1.2
	local interval: number = if racing then attr("Interval") else 1.65
	local target = if racing then (attr("Lane") - 2) * 6 else 0
	x += (target - x) * (1 - math.exp(-dt * 19))
	ship:PivotTo(cf(x, 0.88 + math.sin(time() * 4) * 0.07, 0) * angle(0, 0, (x - target) * 0.09))
	travel += (if racing then 24 else 6) * dt
	for i, p in ticks do
		p.Position = v(0, 0.035, (travel + i * 5) % 140 - 125)
	end
	for i, p in pylons do
		p:PivotTo(cf(-11, 2, (travel + i * 16) % 144 - 130) * angle(0, 0, 0.27))
	end
	for i, row in gates do
		local safe = tonumber(route:sub(gate + i - 1, gate + i - 1))
		for slot, model in row do
			local lane = if safe then (safe + slot - 2) % 3 + 1 else 2
			model:PivotTo(cf((lane - 2) * 6, if safe then 0.09 else -30, -eta * 24))
		end
		interval = math.max(0.97, interval - 0.04)
		eta += interval
	end
end
local function resize()
	local size = camera.ViewportSize
	local ratio = size.X / math.max(1, size.Y)
	local back = math.max(15, 16 / math.max(0.4, ratio))
	camera.CFrame = CFrame.lookAt(v(0, back * 0.53, back), v(0, 2, -9))
	camera.FieldOfView = 62
end
camera:GetPropertyChangedSignal("ViewportSize"):Connect(resize)
resize()
RunService.PreRender:Connect(render)
