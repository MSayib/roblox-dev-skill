local deadline = os.clock() + 8
while not icon.IsLoaded and os.clock() < deadline do
    task.wait()
end
__skilltest.check("image texture loaded", icon.IsLoaded)
