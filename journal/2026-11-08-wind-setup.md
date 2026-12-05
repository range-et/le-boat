# First wind setup

Date: November 8, 2026  
Entry: 005

I tried Hawa 0.5 with the Love Park building geometry.
Two west-wind setup trials ran on the Mac GPU.
The completed trial used 24 m cells and covered about 333 simulated seconds.

That grid was too coarse for the pond.
Only two fluid sample sites lay over the water at 24 m height.
The run also exceeded the intended local lattice Mach range.
I have kept it as a rejected setup experiment.
It does not establish the wind that the boat will experience.

The next proposal uses linked city, neighbourhood and pond simulations.
The fine case would cover the entire water footprint at 0.5 m spacing.
I have prepared sample locations at four heights above the water.

Hawa can export flow fields. It cannot yet use them as spatial boundary conditions for another case.
Its large-grid viscosity limit also needs work.
The linked study remains pending.
See the [setup record](../studies/love-park/wind-study/README.md) for the proposed domains and current limits.
