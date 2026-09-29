// Night with Grandpa - see GNMenuPlayerController.h for why this class exists.
// It is three lines of behaviour and the header carries the reasoning.

#include "GNMenuPlayerController.h"

AGNMenuPlayerController::AGNMenuPlayerController()
{
	// Legal HERE and only here: a derived class can write a protected member of
	// its base. From AGNCharacter this same assignment is C2248.
	//
	// bShouldPerformFullTickWhenPaused is what keeps Esc working while the game
	// is paused. Without it, pausing once is permanent: the world stops ticking,
	// the controller stops processing input, HandleMenuToggle is never called, and
	// nothing can unpause.
	bShouldPerformFullTickWhenPaused = true;

	// Recorded so TicksWhilePaused() can answer, since the engine's flag cannot
	// be read from outside the class either.
	bTicksWhilePaused = bShouldPerformFullTickWhenPaused;
}
