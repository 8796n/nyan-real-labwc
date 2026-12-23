/* SPDX-License-Identifier: GPL-2.0-only */
/* Copyright (C) 2026 8796n <info@8796.jp> */
#define _POSIX_C_SOURCE 200809L
#include <stdlib.h>
#include <string.h>
#include <wayland-server-core.h>
#include "labwc.h"
#include "view.h"
#include "window-position.h"
#include "nyan-window-position-v1-protocol.h"

static void
destroy(struct wl_client *client, struct wl_resource *resource)
{
	wl_resource_destroy(resource);
}

static void
snapshot(struct wl_client *client, struct wl_resource *manager, uint32_t id)
{
	struct wl_resource *resource = wl_resource_create(client,
		&nyan_window_position_snapshot_v1_interface, 1, id);
	if (!resource) {
		wl_client_post_no_memory(client);
		return;
	}
	unsigned count = 0;
	bool truncated = false;
	struct view *view;
	wl_list_for_each(view, &server.views, link) {
		if (!view->mapped || view->minimized || view->current.width <= 0
				|| view->current.height <= 0) {
			continue;
		}
		if (count == 256) {
			truncated = true;
			break;
		}
		++count;
		/* Bound application-controlled strings; no titles are transmitted. */
		const char *app_id = strnlen(view->app_id, 513) > 512
			? "" : view->app_id;
		pid_t pid = view->impl->get_pid ? view->impl->get_pid(view) : 0;
		nyan_window_position_snapshot_v1_send_window(resource,
			pid > 0 ? (uint32_t)pid : 0, app_id,
			view->current.x, view->current.y,
			view->current.width, view->current.height,
			view == server.active_view);
	}
	nyan_window_position_snapshot_v1_send_done(resource, truncated);
	wl_resource_destroy(resource);
}

static const struct nyan_window_position_manager_v1_interface implementation = {
	.destroy = destroy,
	.snapshot = snapshot,
};

static void
bind_manager(struct wl_client *client, void *data, uint32_t version, uint32_t id)
{
	struct wl_resource *resource = wl_resource_create(client,
		&nyan_window_position_manager_v1_interface, 1, id);
	if (!resource) {
		wl_client_post_no_memory(client);
		return;
	}
	wl_resource_set_implementation(resource, &implementation, NULL, NULL);
}

void
nyan_window_position_init(void)
{
	const char *enabled = getenv("LABWC_NYAN_WINDOW_POSITION");
	if (!enabled || strcmp(enabled, "1")) {
		return;
	}
	if (!wl_global_create(server.wl_display,
			&nyan_window_position_manager_v1_interface, 1, NULL, bind_manager)) {
		wlr_log(WLR_ERROR, "cannot create optional window position interface");
	}
}
