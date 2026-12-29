# Walking captures

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

[CMU](https://mocap.cs.cmu.edu/) permits commercial projects worldwide. Bruce Hahne imposes no additional restrictions on this BVH conversion. [Saved notice](LICENSE.txt) · [Usage rights](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt#L169-L184) · [Catalogue](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/cmu-mocap-index-text.txt)

- [16_17.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/016/16_17.bvh) · stepped turn · SHA-256 91f57b476b9c678239b1d1353bb752acbfc91fa9e564082ccd57b5ab40124619
- [16_15.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/016/16_15.bvh) · level walking · SHA-256 7459cd4be169477b4e2c629075a9cde9436e37a87cdf4e774574400f4ec942d8
- [16_34.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/016/16_34.bvh) · slow walk and stop, from the studio CMU archive · SHA-256 63ae6dc70dca57e30edc4647e10a3972a30d59227875f64f3a61e6b5f0369e2c

Unedited 120 Hz captures. The [retargeter](../walk.py) skips the alignment frame and normalizes the stride, locks flat contacts and adds balance, anticipation and head follow.

## Additional locomotion sources

Same usage terms as above. The [cycle retargeter](../locomotion.py) adapts the slow walk into a tired walk and uses staged contacts on top of the captured curves.

- [07_04.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/007/07_04.bvh) · slow walk · SHA-256 320fceb9f8269b8d44f5142385e98e236eccc24cee3728d8227a4933abb82564
- [16_35.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/016/16_35.bvh) · run/jog · SHA-256 d20d54a9ccebd7aaf4aa6c4d7662c4905d47009401895de216a914edecf287be
- [76_09.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/076/76_09.bvh) · walking backwards · SHA-256 d1bcce65dd2c2095a14be76dc3874bde2adff5c900fdec2432c77d78668663de
- [82_10.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/082/82_10.bvh) · sad walk forward · SHA-256 ffcc19825419a17c7c5ca16354d61b31abe1c62098a06dcfaf9b4e24722d6881
- [82_12.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/082/82_12.bvh) · happy or fast walk forward · SHA-256 431488d584bda97bb4843e91ba8438c609dd5ee296cf2ea52252d60b7031bec3
- [141_33.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/141/141_33.bvh) · Walk Sideways, Foot to Foot · SHA-256 46f9cb8efecbe4ed071df093e20dcaeb9b82fa8d14cfcfaa91079cfcd921bb54

## Performance timing

The same usage terms apply. These tracks guide timing and secondary movement in [the acting module](../acting.py). Body placement, props, facial acting and contact poses are authored for this rig.

- [13_14.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/013/13_14.bvh) · laugh · SHA-256 743dd4e8f497df33f8ce84182ab34710fe864fabb5e7ba21f3e220f7d11affcb
- [13_27.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/013/13_27.bvh) · direct traffic, wave, point · SHA-256 a39a336da6aedd372ea4f129f02a634a775853a92786510fad5a2a64356ad3ed
- [23_03.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/023/23_03.bvh) · A sits, holds face in hands; B kneels, comforts A (2 subjects - subject B) · SHA-256 eaa0a560e6023beaf33de4c629d198ceb93f3faf02e65f7d4a2c34e7a3cc6dec
- [26_09.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/026/26_09.bvh) · bend, pick up · SHA-256 9e37004de67649b0f00a2ca92703ffd67fd325f1d9acf3d34633c30ed2ceb578
- [79_72.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/079/79_72.bvh) · crying · SHA-256 5ec113c61a34715ad297fb8c897ed143b99bf68bb653b4116626d3656a63fdee
- [111_02.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/111/111_02.bvh) · Bow · SHA-256 a6af93afd07ec627725546296fc21767f8760fbc2eccc46f8bed2d88d78cd41e
- [111_25.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/111/111_25.bvh) · Shrug · SHA-256 1105724204fcd10a7fc7c32df7f0e8c29a0c2ac7a4fc21d9edeedc3be38263a5
- [113_08.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/113/113_08.bvh) · Lay down and get up · SHA-256 4a5b6784c5d8074e503cbdd64987c4899bc433572e51d77f1d14ba321cf16a94
- [143_18.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/data/143/143_18.bvh) · Sit Down And Get Up · SHA-256 1b55e3b6fe9254c14acc5cc53cd6e8ede16d21682029c4ccf56d374d612f508f
