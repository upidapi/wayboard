let
  pkgs = import <nixpkgs> {};
in
  pkgs.mkShellNoCC {
    packages =
      []
      ++ (with pkgs; [
        vlc
      ])
      ++ (with pkgs.python3Packages; [
        python-vlc
        keyboard
      ]);
  }
