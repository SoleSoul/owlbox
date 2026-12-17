#include "actions.h"
#include "app_menu.h"
#include "openbox.h"
#include "prompt.h"
#include "gettext.h"

/* owlbox: open the configuration file in the default text editor.  xdg-open
   would open it as XML, in a web browser often.

   <action name="EditConfig"/> */

static gboolean run_func(ObActionsData *data, gpointer options);

void action_editconfig_startup(void)
{
    actions_register("EditConfig", NULL, NULL, run_func);
}

/* Always return FALSE because its not interactive */
static gboolean run_func(ObActionsData *data, gpointer options)
{
    GError *error = NULL;
    gchar *path, *msg = NULL;

    if (!(path = ob_config_file_to_edit(&error))) {
        msg = g_strdup_printf(_("Unable to copy the configuration: %s"),
                              error->message);
        g_error_free(error);
    } else if (!app_menu_open_file(path, "text/plain"))
        msg = g_strdup_printf(_("No text editor was found to open %s. "
                                "Install one, or choose it in Owlbox "
                                "Settings' Default Applications."), path);
    if (msg) prompt_show_message(msg, "Owlbox", _("Close"));
    g_free(msg);
    g_free(path);
    return FALSE;
}
