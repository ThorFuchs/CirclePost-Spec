// Generated from exact W04-R1 wire-contract.json; verified by TestRouteCatalog.
package gateway

var routes = []route{
	{"GET", "/v1/capabilities", "getCapabilities", ""},
	{"PUT", "/v1/circles/{circleID}", "provisionCircle", "application/json"},
	{"POST", "/v1/circles/{circleID}/activation", "confirmCircleActivation", "application/json"},
	{"GET", "/v1/circles/{circleID}/head", "getCircleHead", ""},
	{"POST", "/v1/circles/{circleID}/messages", "appendMessage", "application/octet-stream"},
	{"GET", "/v1/circles/{circleID}/messages", "fetchMessages", ""},
	{"POST", "/v1/circles/{circleID}/leave", "leaveCircle", ""},
	{"PUT", "/v1/circles/{circleID}/push-subscriptions/{subscriptionID}", "registerPushSubscription", "application/json"},
	{"DELETE", "/v1/circles/{circleID}/push-subscriptions/{subscriptionID}", "unregisterPushSubscription", ""},
	{"PUT", "/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}", "registerAuthorizationKeyRotation", "application/json"},
	{"POST", "/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}/confirm", "confirmAuthorizationKeyRotation", ""},
	{"POST", "/v1/circles/{circleID}/formation-abort", "abortCircleFormation", "application/json"},
}
