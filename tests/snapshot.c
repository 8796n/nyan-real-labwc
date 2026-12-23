/* SPDX-License-Identifier: MIT */
/* Prints one snapshot: pid, x, y, width, height, active, app_id. Exits 77
 * when the compositor does not offer the protocol. */
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <wayland-client.h>
#include "nyan-window-position-v1-client.h"

static struct nyan_window_position_manager_v1 *manager;
static int complete, truncated;

static void window(void *data, struct nyan_window_position_snapshot_v1 *snapshot,
	uint32_t pid, const char *app_id, int32_t x, int32_t y,
	int32_t width, int32_t height, uint32_t active)
{
	printf("%u\t%d\t%d\t%d\t%d\t%u\t%s\n",
		pid, x, y, width, height, active, app_id);
}

static void done(void *data, struct nyan_window_position_snapshot_v1 *snapshot,
	uint32_t is_truncated)
{
	complete = 1;
	truncated = is_truncated;
	nyan_window_position_snapshot_v1_destroy(snapshot);
}

static const struct nyan_window_position_snapshot_v1_listener snapshot_listener = {
	.window = window, .done = done,
};

static void global(void *data, struct wl_registry *registry, uint32_t id,
	const char *interface, uint32_t version)
{
	if (!strcmp(interface, "nyan_window_position_manager_v1")) {
		manager = wl_registry_bind(registry, id,
			&nyan_window_position_manager_v1_interface, 1);
	}
}

static void removed(void *data, struct wl_registry *registry, uint32_t id) {}
static const struct wl_registry_listener registry_listener = {global, removed};

int main(void)
{
	alarm(3);
	struct wl_display *display = wl_display_connect(NULL);
	if (!display) return 2;
	struct wl_registry *registry = wl_display_get_registry(display);
	wl_registry_add_listener(registry, &registry_listener, NULL);
	if (wl_display_roundtrip(display) < 0) return 2;
	if (!manager) {
		wl_registry_destroy(registry);
		wl_display_disconnect(display);
		return 77;
	}
	struct nyan_window_position_snapshot_v1 *snapshot =
		nyan_window_position_manager_v1_snapshot(manager);
	nyan_window_position_snapshot_v1_add_listener(snapshot, &snapshot_listener, NULL);
	while (!complete)
		if (wl_display_dispatch(display) < 0) return 2;
	nyan_window_position_manager_v1_destroy(manager);
	wl_registry_destroy(registry);
	wl_display_disconnect(display);
	return truncated ? 3 : 0;
}
