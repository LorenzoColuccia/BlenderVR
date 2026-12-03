import gpu


def build(name, uniforms, inputs, varyings, vertex, fragment):
    iface = gpu.types.GPUStageInterfaceInfo(name + "_iface")
    for kind, varying in varyings:
        iface.smooth(kind, varying)
    info = gpu.types.GPUShaderCreateInfo()
    for kind, uniform in uniforms:
        info.push_constant(kind, uniform)
    for slot, (kind, attribute) in enumerate(inputs):
        info.vertex_in(slot, kind, attribute)
    info.vertex_out(iface)
    info.fragment_out(0, "VEC4", "FragColor")
    info.vertex_source(vertex)
    info.fragment_source(fragment)
    return gpu.shader.create_from_info(info)


def make(state, name, uniforms, inputs, varyings, vertex, fragment):
    if state["shader"] is None and not state["failed"]:
        try:
            state["shader"] = build(name, uniforms, inputs, varyings, vertex, fragment)
        except Exception as error:
            state["failed"] = str(error) or type(error).__name__
    return state["shader"]
