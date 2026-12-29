# Contexts

[manifest.csv](manifest.csv) is the input list used by the experiment. [prepare.py](../scripts/prepare.py) normalizes CXT labels and scales UCI tables. Each normalized CXT has synthetic position labels `g0, …` and `a0, …`; these are identifiers, not measurements. Use the linked original at the manifest revision to map them back. For categorical fields the order is original field order then lexicographic order of observed values. Rows preserve original order, even where incidence is duplicated. The 450 `rD-II` contexts plus `random50` are new pseudorandom draws, not upstream matrix files.

- Miss Marple, Animals and Seasoning Planner: [fcatools/contexts](https://github.com/fcatools/contexts), Robert Jäschke, Angelina Eckert, Anna Schwerdtel et al.; CC0 1.0.
- Living and A5: [domduerr/odis test data](https://github.com/domduerr/odis/tree/aedbd4ef319cbae2ef27ad1b6ea9f157270ac720/test_data); [upstream license](ODIS-LICENSE.txt).
- Bob Ross, Segments and Mushroom: [xflr6/concepts examples](https://github.com/xflr6/concepts/tree/e150d1a33d1d1d70ab59f8acc78f9147fabc926d/examples); [repository license](CONCEPTS-LICENSE.txt). Repository licenses do not supersede original data terms. See also [FiveThirtyEight's Bob Ross project](https://github.com/fivethirtyeight/data/tree/master/bob-ross) and [UCI Mushroom](https://archive.ics.uci.edu/dataset/73/mushroom).
- [Zoo](https://archive.ics.uci.edu/dataset/111/zoo) and [Nursery](https://archive.ics.uci.edu/dataset/76/nursery), UCI Machine Learning Repository ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)); transformed from categorical CSVs to one-hot binary matrices. Zoo omits the object-name field. Both include the class.

See [the source review](../references.md) for published comparison datasets, variants and caveats. Verify a fresh checkout against the supplied manifest rather than assuming a similarly named dataset is interchangeable.
