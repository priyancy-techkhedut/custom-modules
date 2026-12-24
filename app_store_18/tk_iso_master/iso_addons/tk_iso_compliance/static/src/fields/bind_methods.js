/**
 * Owl 2 calls a method named in a template handler (t-on-click="() => goTo(id)") without the component as `this`.
 * Binding the component's own methods once, in setup(), makes those handlers work. Getters are left alone.
 */
export function bindMethods(component) {
    const proto = Object.getPrototypeOf(component);
    for (const name of Object.getOwnPropertyNames(proto)) {
        if (name === "constructor" || name === "setup") {
            continue;
        }
        const descriptor = Object.getOwnPropertyDescriptor(proto, name);
        if (typeof descriptor.value === "function") {
            component[name] = descriptor.value.bind(component);
        }
    }
}
