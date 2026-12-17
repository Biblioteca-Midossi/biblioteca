# making script so no more manual upgrades..
# can be run from root

echo "Updating bun packages.."

# update bun deps
bun update && bun i && bun prune

echo
echo "Bun packages updated successfully!"
echo

echo "Updating python packages.."

# update python deps
uv lock --upgrade && uv sync

echo
echo "Python packages updated successfully"
echo

echo "Full upgrade successful!"