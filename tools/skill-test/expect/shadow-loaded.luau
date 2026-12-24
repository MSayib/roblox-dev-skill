local deadline = os.clock() + 8
while not shadowImage.IsLoaded and os.clock() < deadline do
    task.wait()
end
__skilltest.check("shadow texture loaded", shadowImage.IsLoaded)
