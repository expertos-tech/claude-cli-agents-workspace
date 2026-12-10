-- Installed by telemetry-relay (macos/install-relay.sh); a reinstall overwrites this app.
-- The launcher of the telemetry relay: with the service running it opens the screen in the browser; stopped, it
-- shows a notification with the command that starts it. It never starts the service itself. No variable is named
-- running: a reserved word of AppleScript (error -10006).
property serviceLabel : "com.aiworkspace.telemetry-relay"
-- Filled in by the installer: RELAY_UI_LISTEN of the env file when it is a 127.0.0.1:<port> address, else the default.
property screenAddress : "http://@UI_ADDRESS@/"
property startCommand : "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist"

on run
	set serviceState to ""
	try
		set serviceState to do shell script "/bin/launchctl print gui/$(/usr/bin/id -u)/" & serviceLabel
	end try
	if serviceState contains "state = running" then
		open location screenAddress
	else
		display notification "Start it in a terminal: " & startCommand with title "Telemetry relay is stopped"
	end if
end run
